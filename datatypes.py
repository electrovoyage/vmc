from constructor import vmcConstructor
from special_entities import *
from lark import Tree, Token
from typing import Optional
from instance import *

@vmcConstructor("Input[]", str)
def vmcInputArray(*vmcArgs, size: int, parent: Instance, **kwargs) -> list[InstanceInput]:
    format = vmcArgs[0]
    return inputArray(size, format, parent)

def inputArray(size: int, format: str, parent: Instance) -> list[InstanceInput]:
    inputs: list[InstanceInput] = []
    for i in range(size):
        inputs.append(
            InstanceInput(
                format.replace("#", str(i)),
                parent
            )
        )
        
    return inputs

def outputArray(size: int, format: str, parent: Instance) -> InstanceOutput:
    outputs: list[InstanceOutput] = []
    for i in range(size):
        outputs.append(
            InstanceOutput(
                format.replace("#", str(i)),
                parent
            )
        )
        
    return outputs

BOOL = 'bool'
INT = 'int'
FLOAT = 'float'
STRING = 'string'
INPUT = 'Input'
OUTPUT = 'Output'
ENTITY = "Entity"

basicDataTypes = (BOOL, INT, FLOAT, 'str')

def getRealDataType(vartype: Tree) -> tuple[bool, str | None]:
    '''
    If given `vartype` is an `arraytype`, return `true` and its `basicvartype`.
    Else return `false` and the `vartype`'s `basicvartype`.
    '''
    realtype = vartype.children[0]
    if realtype.data == "arraytype":
        return (True, str(realtype.children[0].children[0]))
    # The only type for which this is true is Entity<T>.
    elif isinstance(realtype.children[0], Tree):
        subtree = realtype.children[0]
        return (False, ("Entity", str(subtree.children[0])))
    else:
        return (False, str(realtype.children[0]))
    
def getArraySize(vartype: Tree) -> int | str:
    '''
    Get expression defining the array's size.
    If integer literal, return its value.
    If instance template parameter, return its name.
    '''
    arraytype = vartype.children[0]
    arraysize = arraytype.children[1]
    size_term: Token = arraysize.children[0].children[0]
    
    if size_term.type == "INT_VALUE":
        return int(size_term)
    else:
        return str(size_term)
    
registeredDataTypes: dict[str, type] = {
    "int": int,
    "float": float,
    "string": str,
    "bool": bool,
    "Input": InstanceInput,
    "Output": InstanceOutput,
    "Entity": VMCEntity,
    "Counter": CounterEntity
}

assignmentToPyType: dict[str, type] = {
    "intassignment": int,
    "floatassignment": float,
    "boolassignment": bool,
    "stringassignment": str
}

# Key = type
# Value = types the key type can be implicitly converted to
possibleConversions: dict[type, list[type]] = {
    int: (float, int),
    float: (float, ),
    bool: (float, int, bool),
    str: (str, )
}

def convertArgument(argument: Token) -> object:
    '''
    Convert one argument (e.g. as seen in `func_arguments`) to a Python object of the appropriate type.
    '''
    match argument.type:
        case "BOOL_VALUE":
            if str(argument) in ("true", "1"): return True
            elif str(argument) in ("false", "0"): return False
        case "INT_VALUE":
            return int(argument)
        case "FLOAT_VALUE":
            return float(argument)
        case "STRING_VALUE" | "ESCAPED_STRING":
            # Strings are already escaped and quoted
            return eval(argument, {}, {})
        
    raise TypeError(f"{argument} could not be converted to a Python object (unknown type {argument.type})")

def convertArguments(args: list[Token]) -> list[object]:
    '''
    Convert a `func_arguments` node's children into a list of the appropriate data type objects.
    '''
    converted: list[object] = []
    for argument in args:
        converted.append(convertArgument(argument))
        
    return converted

def getDataTypes(objects: list[object]) -> list[type]:
    return [type(i) for i in objects]
    
class Variable[T]:
    '''
    Object that holds data about a VMC variable.
    '''
    
    value: T
    basetype: type = T
    name: str
    
    def __init__(this, name: str, initialValue: Optional[T] = None):
        this.name = name
        this.value = initialValue
        
    def __str__(this) -> str:
        return f'<Variable {this.name} value={this.value}>'
    
    def __repr__(this) -> str:
        return this.__str__()
    
class ArrayVariable[T](Variable[list[T]]):
    '''
    Object that holds data about a VMC array-type variable.
    '''
    
Scope = dict[str, Variable]