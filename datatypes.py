from instance import *
from lark import Tree
from typing import Optional
from typing_inspect import get_bound

def inputArray(size: int, format: str, parent: Instance) -> InstanceInput:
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
    
class Variable[T]:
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