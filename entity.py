from dataclasses import dataclass
from typing import Optional, Any

@dataclass(slots=True)
class VMCEntity:
    '''
    Representation of a Source entity.
    '''
    
    extern: bool
    keyvalues: dict[str, str]
    # This is an Instance but that doesn't exist at this point in the code
    parent: object
            
    _classname: str
    
    def __init__(this, extern: bool, keyvalues: dict[str, str], parent: object, _classname: str):
        this.extern = extern
        this.keyvalues = keyvalues
        this.parent = parent
        this._classname = _classname
        
        parent.entities.append(this)
    
    @property
    def targetname(self) -> str:
        return self.keyvalues.get("targetname", None)
    
@dataclass(slots=True)
class Connection[T]:
    '''
    Representation of what's an input for one entity and an output for another.
    '''
    
    originator: VMCEntity
    output: str
    
    target: VMCEntity
    input_: str
    parameterOverride: Optional[T] = None
    