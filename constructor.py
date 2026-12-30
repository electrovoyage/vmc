from typing import TypeVar, Callable, Any
from dataclasses import dataclass

@dataclass
class VMCConstructor[T]:
    '''
    Container for data about a class constructor VMC can use.
    '''
    
    method: Callable[[Any], T]
    arguments: list[type]

# Key: VMC type name
# Value: Python constructor functions
registeredConstructors: dict[str, list[VMCConstructor]] = {}

def vmcConstructor(typeName: str, *arguments: list[type]) -> Callable:
    '''
    Register the function as a constructor for VMC type `typeName` whose
    arguments are of types indicated by `*arguments`.
    For constructors attached to classes, decorate with `classmethod` first:
    ```
@vmcConstructor("Input", str)
@classmethod
def inputCtor(cls, ...): ...
    ```
    '''
    
    def _constructor(method: Callable) -> Callable:
        nonlocal arguments

        registeredConstructors.setdefault(typeName, [])
        registeredConstructors[typeName].append(VMCConstructor(method, arguments))
        
        return method
    
    return _constructor