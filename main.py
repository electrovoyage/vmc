from vmccallable import VMCCallable
from lark import Lark, Tree, Token
from special_entities import *
import lark.exceptions
import variable_entity
from instance import *
import constructor
import datatypes
import argparse
import sys

parser = argparse.ArgumentParser("vmc")

dump_group = parser.add_mutually_exclusive_group()

dump_group.add_argument('-di', "--dump-instance-scope", help="Print the variables in each instance's scope. Intended for debugging.", action='store_true')
dump_group.add_argument('-fd', '--full-dump', help='Output all generated instance information to indicated file for debugging.', type=str, dest='full_dump_filename')

parser.add_argument("FILES", type=str, action='append')
args = parser.parse_args()

with open("grammar.lark", "r") as f:
    lexer = Lark(f.read(), propagate_positions=True)
    
def realizeScopeVariables(scope: datatypes.Scope, prefix: str, instance: Instance):
    for name, var in scope.items():
        # Do not create containers for I/O and logic entities
        if type(var.value).__name__ not in datatypes.basicDataTypes: continue
        
        varEntType = variable_entity.pyTypeToVarEntType.get(type(var.value), None)
        if varEntType is None:
            raise NotImplementedError(f'realizeScopeVariables cannot place variable of type {type(var.value)}')
        
        varEntType(instance, f'var {prefix}::{name}', var.value)
    
def buildStatementBlock(statements: list[Tree], instance: Instance, instanceScope: datatypes.Scope, outerScope: datatypes.Scope, caller: VMCEntity, callerOutput: str, nodeName: str, delay: float = 0) -> tuple[VMCEntity, str]:
    innerScope: datatypes.Scope = {}
    thisNodeName = f'{nodeName}-l{statements[0].meta.line}:{statements[-1].meta.end_line}'
    entryPoint = CompRelayEntity(thisNodeName, delay, False, instance, False)
    
    for statement in statements:
        statement_type = statement.data
        statement_data = statement.children
        
        match statement_type:
            case "function_call":
                func_name, args_node = statement_data
                pyArgs = datatypes.convertArguments(args_node.children)
                func: datatypes.Variable | None = instanceScope.get(func_name, None)
                if func is None:
                    raise NameError(f'no function or output named {str(func_name)!r} in instance scope')
                elif not issubclass(type(func.value), VMCCallable):
                    raise TypeError(f'{type(func.value).__name__!r} object is not callable')

                func.value(*pyArgs, caller=entryPoint, callerOutput="OnTrigger", instance=instance, scope=outerScope | innerScope)
                
            case "flowcontrol_statement":
                fc_type = statement.children[0].data
                match fc_type:
                    case "delayed_statement":
                        delay = datatypes.convertArgument(statement.children[0].children[0])
                        nextEnt, nextInput = buildStatementBlock(
                            statement.children[1].children,
                            instance,
                            instanceScope | outerScope,
                            innerScope,
                            innerScope,
                            "OnTrigger",
                            nodeName,
                            delay
                        )
                        instance.connections.append(Connection(
                            entryPoint,
                            "OnTrigger",
                            nextEnt,
                            nextInput
                        ))
                        
            case unknown_func_statement_type:
                raise NotImplementedError(f'unknown function statement type {unknown_func_statement_type}')
            
    realizeScopeVariables(innerScope, thisNodeName, instance)
    return (entryPoint, "Trigger")
    
def processInputFunction(statement: Tree, instance: Instance, scope: datatypes.Scope):
    '''
    Process one input function, as defined in the grammar file.
    '''
    funcdefnode = statement.children[0]
    if len(funcdefnode.children) > 2:
        *mutators, inputnode, effectnode = funcdefnode.children
    else:
        inputnode, effectnode = funcdefnode.children
        
    # Find originator
    originator: VMCEntity
    originator_output: str
    originator_node: Tree | Token = inputnode.children[0].children[0]
    originator_type = str(inputnode.children[0].data)
    originator_name = str(originator_node)
    
    match originator_type:
        case "defined_input":
            for input in instance.inputs:
                if input.targetname == originator_name:
                    originator = input
                    originator_output = "OnTrigger"
                    break
            else:
                raise NameError(f'instance input {originator_name!r} not defined')
        case "entity_input":
            target, output = inputnode.children[0].children

            error_msg = f'entity {str(target)!r} not defined'
            for entity in instance.entities:
                if issubclass(type(entity), InstanceIOEntity): continue
                if entity.targetname != target: continue
                if entity.extern:
                    error_msg += ' in instance (cannot add outputs to extern entities)'
                    continue
                
                # Whatever entity we've found is NOT instance I/O, is NOT extern and is named correctly.
                # That means we've found the one and can break.
                originator = entity
                originator_output = output
                break
            else:
                raise NameError(error_msg)
        case unknown:
            raise NotImplementedError(f"unknown input type {unknown!r}")
    
    # Find or compile target
    effect_type_node = effectnode.children[0]
    effect_type = effect_type_node.data
    
    targetEnt: VMCEntity
    targetInput: str
    
    match effect_type:
        case "instance_output_effect":
            outputName: str = str(effect_type_node.children[0])
            for output in instance.outputs:
                if output.targetname == outputName:
                    targetEnt = output
                    targetInput = "Trigger"
                    break
            else:
                raise NameError(f'instance output {outputName!r} not defined')
        case "function_body":
            targetEnt, targetInput = buildStatementBlock(
                effect_type_node.children[0].children,
                instance,
                scope,
                {},
                originator,
                originator_output,
                f'func_{originator.targetname}.{originator_output}')
        case "entity_output_effect":
            raise NotImplementedError("entity_output_effect is not ready yet")
        
    # We know who starts the function and its effect, so all that's
    # left to do is link the cause and effect.
    newConnection = Connection(originator, originator_output, targetEnt, targetInput)
    instance.connections.append(newConnection)
        
def processStatement(statement: Tree, instance: Instance, scope: datatypes.Scope):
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
            
            if varName in scope.keys():
                raise NameError(f'a variable named {varName} already exists in the current scope')
            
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
                if pyBaseDataType.__name__ in datatypes.basicDataTypes:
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
        case "input_function_definition":
            processInputFunction(statement, instance, scope)    
        case other_type:
            raise NotImplementedError(f'statement type {other_type} unimplemented')
        
def processInstance(data: Tree, filename: str):
    name = str(next(data.find_data("instance_name")).children[0])
    print(f'processing instance {name}')
    instance = Instance(name)
    
    # for instance-scope variables (fields)
    instanceScope: datatypes.Scope = {}
    for statement in data.find_data("statement"):
        try:
            processStatement(statement, instance, instanceScope)
        except Exception as e:
            print(f'[{filename}:{statement.meta.line}] error: {e.args[0]}')
            sys.exit(3)
            
    print('- realizing instance variables')
    realizeScopeVariables(instanceScope, "", instance)
    
    print('- connecting instance I/O')
    instance.connect_io()
            
    if args.full_dump_filename:
        with open(args.full_dump_filename, 'a') as dump:
            dump.write(f'\nFile: {filename}\n')
            dump.write(f'Instance: {instance.name}\n')
            
            dump.write('Inputs:\n')
            for input_ in instance.inputs:
                dump.write(f'  {input_.targetname}\n')
                
            dump.write('Outputs:\n')
            for output in instance.outputs:
                dump.write(f'  {output.targetname}\n')
                
            dump.write('Entities:\n')
            entities_written = 0
            for entity in instance.entities:
                dump.write(f'  {'extern ' if entity.extern else ''}{entity._classname}\n')
                for key, value in entity.keyvalues.items():
                    dump.write(f'  - {key}: {value}\n')
                    
                entities_written += 1
                
            if entities_written == 0: dump.write('  <none>\n')
            
            dump.write('Connections:\n')
            connection_infos: list[tuple[str, str]] = []
            for connection in instance.connections:
                connection_infos.append((f'  {connection.originator.targetname}.{connection.output}', f'{connection.target.targetname}.{connection.input_}'))
                
            if len(connection_infos) == 0: dump.write('<none>\n')
            else:
                longest_left_column = max([len(i[0]) for i in connection_infos])
                for (left, right) in connection_infos:
                    dump.write(left.ljust(longest_left_column, ' '))
                    dump.write(' -> ')
                    dump.write(right)
                    dump.write('\n')
            
    elif args.dump_instance_scope:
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
        
if args.full_dump_filename:
    # clear the file
    with open(args.full_dump_filename, 'w') as f:
        f.write('-- VMC instance information dump --')
        
for file in args.FILES:
    processOneFile(file)