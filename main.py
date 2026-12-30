from special_entities import *
from lark import Lark, Tree
from typing import Any
from instance import *
import constructor
import datatypes

with open("grammar.lark", "r") as f:
    lexer = Lark(f.read())
    
with open("bigtest.vmc", "r") as f:
    tree = lexer.parse(f.read())
    with open("bigtest.ast", "w") as f2:
        f2.write(tree.pretty())
        
def processStatement(statement: Tree, instance: Instance, scope: dict[str, object]):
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
            print(f'  - variable {prettyPrintDataType} {varName}')
            
            varValue: object = None
            if varInitializer:
                print('    - processing initializer')
                initializerNode: Tree = varInitializer.children[0]
                initializerType = initializerNode.data
                match initializerType:
                    case "func_arguments":
                        args = initializerNode.children
                        pyArgs = datatypes.convertArguments(args)
                        requiredTypes = tuple(type(i) for i in pyArgs)
                        requiredTypeNames = tuple(i.__name__ for i in requiredTypes)
                        print(f'      - lookup constructor ({', '.join(requiredTypeNames)})')
                        
                        ctorOverloads = constructor.registeredConstructors.get(dataTypeName, [])
                        for overload in ctorOverloads:
                            if overload.arguments == requiredTypes:
                                kwargs = {
                                    "parent": instance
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
                        
            scope[varName] = pyDataType[pyBaseDataType](varName, varValue)
        
def processInstance(data: Tree):
    name = str(next(data.find_data("instance_name")).children[0])
    print(f'processing instance {name}')
    instance = Instance(name)
    
    # for instance-scope variables (fields)
    instanceScope: dict[str, datatypes.Variable[Any]] = {}
    for statement in data.find_data("statement"):
        processStatement(statement, instance, instanceScope)
        #print(instanceScope)
    
for instanceTree in tree.children:
    processInstance(instanceTree)