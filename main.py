from lark import Lark, Tree, Token
from special_entities import *
from typing import Any
import lark.exceptions
from instance import *
import constructor
import datatypes
import argparse
import sys

parser = argparse.ArgumentParser("vmc")
parser.add_argument('-di', "--dump-instance-scope", help="Print the variables in each instance's scope. Intended for debugging.", action='store_true')
parser.add_argument("FILES", type=str, action='append')
args = parser.parse_args()

with open("grammar.lark", "r") as f:
    lexer = Lark(f.read(), propagate_positions=True)
        
        
def processStatement(statement: Tree, instance: Instance, scope: dict[str, object]):
    '''
    Process one statement, as defined in the grammar file.
    '''
    
    statement_type = statement.children[0].data
    match statement_type:
        case "variable_definition":
            varData = list(statement.children[0].children)
            
            varType = varData[0]
            varName = str(varData[1])
            varInitializer = varData[2] if len(varData) == 3 else None
            
            isArray, realDataType = datatypes.getRealDataType(varType)
            arrSize: int | str = None
            
            if isArray:
                arrSize = datatypes.getArraySize(varType)
            
            # Only needed for Entity<T>
            classname: str = None
            if isinstance(realDataType, tuple):
                realDataType, classname = realDataType
            pyBaseDataType: type = datatypes.registeredDataTypes.get(realDataType, None)
            
            if pyBaseDataType is None:
                raise TypeError(f'undefined type {realDataType}')
            
            pyDataType = datatypes.ArrayVariable if isArray else datatypes.Variable
            dataTypeName = realDataType + ('[]' if isArray else '')
            
            prettyPrintDataType = realDataType + (f'[{arrSize}]' if isArray else '')
            print(f'- variable {prettyPrintDataType} {varName}')
            
            varValue: object = None
            if varInitializer:
                print('  - processing initializer')
                initializerNode: Tree = varInitializer.children[0]
                initializerType = initializerNode.data
                
                match initializerType:
                    case "func_arguments":
                        args = initializerNode.children
                        pyArgs = datatypes.convertArguments(args)
                        requiredTypes = tuple(type(i) for i in pyArgs)
                        requiredTypeNames = tuple(i.__name__ for i in requiredTypes)
                        print(f'    - lookup constructor ({', '.join(requiredTypeNames)})')
                        
                        ctorOverloads = constructor.registeredConstructors.get(dataTypeName, [])
                        for overload in ctorOverloads:
                            if overload.arguments == requiredTypes:
                                kwargs = {
                                    "parent": instance,
                                    "varname": varName
                                }
                                
                                if isArray:
                                    kwargs["size"] = arrSize if isinstance(arrSize, int) else instance.resolveTemplateParameter[int](arrSize)
                                    
                                varValue = overload.method(*pyArgs, **kwargs)
                                break
                        else:
                            candidates = [
                                '- (' + ', '.join([i.__name__ for i in consideredOverload.arguments]) + ')' for consideredOverload in ctorOverloads
                            ]
                            raise TypeError(f"no appropriate constructor found for {dataTypeName}({', '.join(requiredTypeNames)}). Candidates:\n{'\n'.join(candidates)}")        
                        
                    case "variable_assignment":
                        if isArray:
                            msg = "arrays cannot be assigned with ="
                            if dataTypeName in constructor.registeredConstructors.keys():
                                ctor_ref = "one of the constructors" if len(constructor.registeredConstructors[dataTypeName]) > 1 else "the constructor"
                                msg += f" (did you mean to use {ctor_ref}?)"
                                
                            raise TypeError(msg)
                        
                        assignment: Token = initializerNode.children[0].children[0]
                        assigned_value = datatypes.convertArgument(assignment)
                        assignment_type = initializerNode.children[0].data
                        
                        if assignment_type == "extern_entity":
                            if classname is None:
                                raise TypeError("extern() is only valid for Entity<...> types")
                            varValue = VMCEntity(True, {"targetname": assigned_value}, instance, classname)
                        else:
                            # extern() is the only assignment edgecase, others just need to validate
                            # the assigned value.
                            assignedValueType = datatypes.assignmentToPyType[assignment_type]
                            if pyBaseDataType not in datatypes.possibleConversions[assignedValueType]:
                                raise TypeError(f'value {assigned_value} cannot be assigned to variable of type {dataTypeName}')
                            
                            varValue = pyBaseDataType(assigned_value)

                    case actual:
                        raise NotImplementedError(f'{str(actual)!r} type variable definition not yet implemented or unknown')   
                    
            else:
                # No initializer was provided, but basic types (int, float, bool, string)
                # need defaults and inputs/outputs need to be defined.
                if pyBaseDataType in datatypes.basicDataTypes:
                    # int() = 0; float() = 0.0; str() = ''; bool() = False
                    varValue = [pyBaseDataType()] * arrSize if \
                        isArray else pyBaseDataType()
                        
                # Non-basic data type arrays cannot be default-initialized.
                elif isArray:
                    raise ValueError(f'array data type {dataTypeName} cannot be default-initialized (are you missing a constructor call?)')
                elif issubclass(pyBaseDataType, (InstanceInput, InstanceOutput)):
                    varValue = pyBaseDataType(varName, instance)
                elif issubclass(pyBaseDataType, LogicEntityWrapper):
                    varValue = pyBaseDataType(varName, instance, {})
                else:
                    raise ValueError(f'type {dataTypeName} cannot be default-initialized (are you missing a constructor call or assignment?)')
                        
            scope[varName] = pyDataType[pyBaseDataType](varName, varValue)
        
def processInstance(data: Tree, filename: str):
    name = str(next(data.find_data("instance_name")).children[0])
    print(f'processing instance {name}')
    instance = Instance(name)
    
    # for instance-scope variables (fields)
    instanceScope: dict[str, datatypes.Variable[Any]] = {}
    for statement in data.find_data("statement"):
        try:
            processStatement(statement, instance, instanceScope)
        except Exception as e:
            print(f'[{filename}:{statement.meta.line}] error: {e.args[0]}')
            sys.exit(2)
            
    if args.dump_instance_scope:
        print('- dumping scope')
        for name, variable in instanceScope.items():
            print(f'{name}: {variable.value}')
    
def processOneFile(path: str):
    with open(path, "r") as f:
        try:
            tree = lexer.parse(f.read())
        except lark.exceptions.LarkError as e:
            print(f'[{path}] error: {e}')
            sys.exit(1)

        with open("bigtest.ast", "w") as f2:
            f2.write(tree.pretty())
    
    for instanceTree in tree.children:
        processInstance(instanceTree, path)
        
for file in args.FILES:
    processOneFile(file)