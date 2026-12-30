from special_entities import *
from datatypes import *
from instance import *
from entity import *

class VariableEntity[T](VMCEntity):
    '''
    Special entity for keeping and manipulating variable values.
    '''
    classname: str
    def __init__(this, parent: Instance,  name: str, initialValue: T | None = None, **kwargs):
        super().__init__(False, {"targetname": name, **kwargs}, parent, this.classname)
    
class FloatVariableEntity(VariableEntity[float]):
    '''
    Entity to keep and manipulate a float value.
    Represented in the engine by a `math_counter`.
    '''
    classname = "math_counter"
    def __init__(this, parent: Instance, name: str, initialValue: float):
        super().__init__(parent, name, name)
        
        # This has to be done through an input because apparently the startvalue kv
        # rounds float values to ints
        parent.connections.append(Connection[float](
            parent.auto,
            "OnMapSpawn",
            this,
            "SetValue",
            initialValue
        ))
        
class IntVariableEntity(VariableEntity[int]):
    '''
    Entity to keep and manipulate an int value.
    Represented in the engine by a `math_counter`.
    '''
    classname = "math_counter"
    def __init__(this, parent: Instance, name: str, initialValue: int):
        super().__init__(parent, name, startvalue=initialValue)
    
pyTypeToVarEntType: dict[type, type[VariableEntity]] = {
    int: IntVariableEntity,
    float: FloatVariableEntity
}