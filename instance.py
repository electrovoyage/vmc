from special_entities import CompRelayEntity, InstanceProxy
from typing import TypeVar
from entity import *

Instance = type
T = TypeVar("T")

class InstanceOutput(CompRelayEntity):
    '''
    Named instance output, represented by a `comp_relay` firing at the proxy.
    '''
    def __init__(self, targetname, parent: Instance):
        super().__init__(targetname, 0, True, parent, False)
        
        parent.connections.append(Connection(
            self,
            "OnTrigger",
            parent.proxy,
            "ProxyRelay"
        ))

class InstanceInput(CompRelayEntity):
    '''
    Named instance input, represented by a `comp_relay` receiving inputs from the proxy.
    '''
    def __init__(this, targetname: str, parent: Instance):
        super().__init__(targetname, 0, True, parent, False)
        parent.connections.append(Connection(
            parent.proxy,
            "OnProxyRelay",
            this,
            "Trigger"
        ))
    
class InstanceModifier:
    # TODO: stub!
    pass

class Instance:
    name: str
    
    entities: list[VMCEntity]
    outputs: list[InstanceOutput]
    inputs: list[InstanceInput]
    connections: list[Connection]
    
    proxy: InstanceProxy
    template_modifiers: list[InstanceModifier]
    
    def __init__(this, name: str):
        this.entities = []
        this.outputs = []
        this.inputs = []
        this.connections = []
        this.name = name
        
        this.proxy = InstanceProxy(this)
        
    def resolveTemplateParameter[T](this, name: str) -> T:
        raise NotImplementedError("template parameters are currently unsupported")