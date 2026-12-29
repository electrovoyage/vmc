from dataclasses import dataclass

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
    
    @property
    def targetname(self) -> str:
        return self.keyvalues.get("targetname", None)
    
@dataclass(slots=True)
class Connection:
    '''
    Representation of what's an input for one entity and an output for another.
    '''
    
    originator: VMCEntity
    output: str
    
    target: VMCEntity
    input_: str