from entity import *

class CompRelayEntity(VMCEntity):
    '''
    Representation of a HammerAddons `comp_relay`.
    '''
    
    classname = "comp_relay"
    
    def __init__(self, targetname: str, delay: float, enable: bool, parent: object, extern: bool = False):
        kv = {
            "targetname": targetname,
            "delay": delay,
            # Control Type 0 means "is enabled"
            "ctrl_type": 0,
            "ctrl_value": int(enable)
        }
        super().__init__(extern, kv, parent, "comp_relay")
        
class InstanceProxy(VMCEntity):
    '''
    Representation of `func_instance_io_proxy`.
    '''
    classname = "func_instance_io_proxy"
    
    def __init__(self, parent: object):
        super().__init__(True, {"targetname": "proxy"}, parent, self.classname)