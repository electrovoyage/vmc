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
    
class LogicEntityWrapper(VMCEntity):
    '''
    Wrapper class around a logic entity, providing more convenient
    access to its functionality to VMC.
    '''
    classname: str
    def __init__(this, targetname: str, parent: object, **additional_kvs):
        super().__init__(False, {
                "targetname": targetname,
                **additional_kvs
            }, parent, this.classname)
    
class CounterEntity(LogicEntityWrapper):
    '''
    Enhanced representation of `math_counter`.
    '''
    classname = "math_counter"
    
@dataclass(slots=True)
class Connection:
    '''
    Representation of what's an input for one entity and an output for another.
    '''
    
    originator: VMCEntity
    output: str
    
    target: VMCEntity
    input_: str