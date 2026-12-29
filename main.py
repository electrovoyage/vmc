from lark import Lark, Tree
from instance import *
from typing import Any

import datatypes

with open("grammar.lark", "r") as f:
    lexer = Lark(f.read())
    
with open("bigtest.vmc", "r") as f:
    tree = lexer.parse(f.read())
    with open("bigtest.ast", "w") as f2:
        f2.write(tree.pretty())
        
def processStatement(statement: Tree, instance: Instance, scope: dict[str, object]):
    statement_type = statement.children[0].data
    match statement_type:
        case "variable_definition":
            varData = list(statement.children[0].children)
            
            varType = varData[0]
            varName = str(varData[1])
            varInitializer = varData[2] if len(varData) == 3 else None
            
            isArray, realDataType = datatypes.getRealDataType(varType)
            # Only needed for Entity<T>
            classname: str = None
            if isinstance(realDataType, tuple):
                realDataType, classname = realDataType
            pyBaseDataType = datatypes.registeredDataTypes.get(realDataType, None)
            
            if pyBaseDataType is None:
                raise TypeError(f'undefined type {realDataType}')
            
            pyDataType = list[pyBaseDataType] if isArray else pyBaseDataType
            
            varValue: varType = None
            if issubclass(pyDataType, LogicEntityWrapper):
                varValue = pyDataType(varName, instance)
            
            print(varName, pyDataType.__name__)
            variable = datatypes.Variable[pyDataType](varName)
            scope[varName] = variable
        
def processInstance(data: Tree):
    name = str(next(data.find_data("instance_name")).children[0])
    print(f'processing instance {name}')
    instance = Instance(name)
    
    # for instance-scope variables (fields)
    instanceScope: dict[str, datatypes.Variable[Any]] = {}
    for statement in data.find_data("statement"):
        processStatement(statement, instance, instanceScope)
        #print(instanceScope)
    
for instanceTree in tree.children:
    processInstance(instanceTree)