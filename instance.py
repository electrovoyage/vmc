from special_entities import CompRelayEntity
from vmccallable import VMCCallable
from typing import TypeVar
from entity import *

Instance = type
T = TypeVar("T")

class InstanceIOEntity:
    '''
    Empty class for easier differentiation of instance I/O from normal entities.
    '''
    
class InstanceProxy(VMCEntity, InstanceIOEntity):
    '''
    Representation of `func_instance_io_proxy`.
    '''
    classname = "func_instance_io_proxy"
    
    def __init__(self, parent: object):
        super().__init__(False, {"targetname": "proxy"}, parent, self.classname)

class InstanceOutput(CompRelayEntity, InstanceIOEntity, VMCCallable):
    '''
    Named instance output, represented by a `comp_relay` firing at the proxy.
    '''
    def __init__(this, targetname: str, parent: Instance):
        super().__init__(targetname, 0, True, parent, False)
        parent.outputs.append(this)
        
    def __call__(this, *args, caller: VMCEntity, callerOutput: str, **kwargs):
        this.parent: Instance
        this.parent.connections.append(Connection(
            caller,
            callerOutput,
            this,
            "Trigger"
        ))

class InstanceInput(CompRelayEntity, InstanceIOEntity):
    '''
    Named instance input, represented by a `comp_relay` receiving inputs from the proxy.
    '''
    def __init__(this, targetname: str, parent: Instance):
        super().__init__(targetname, 0, True, parent, False)
        parent.inputs.append(this)
    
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
    auto: VMCEntity
    template_modifiers: list[InstanceModifier]
    
    def __init__(this, name: str):
        this.entities = []
        this.outputs = []
        this.inputs = []
        this.connections = []
        this.name = name
        
        this.proxy = InstanceProxy(this)
        this.auto = VMCEntity(
            False,
            {"targetname": "auto"},
            this,
            "logic_auto")
        
    def __repr__(this) -> str:
        return f'<Instance {this.name}>'
    
    def connect_io(this):
        '''
        Create connections between inputs/outputs and proxy.
        '''
        for input in this.inputs:
            this.connections.append(Connection(
                this.proxy,
                "OnProxyRelay",
                input,
                "Trigger"
            ))
        for output in this.outputs:
            this.connections.append(Connection(
                output,
                "OnTrigger",
                this.proxy,
                "ProxyRelay"
            ))
        
    def resolveTemplateParameter[T](this, name: str) -> T:
        raise NotImplementedError("template parameters are currently unsupported")