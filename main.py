from lark import Lark, Tree, Token
from instance import *

with open("grammar.lark", "r") as f:
    lexer = Lark(f.read())
    
with open("bigtest.vmc", "r") as f:
    tree = lexer.parse(f.read())
    with open("bigtest.ast", "w") as f2:
        f2.write(tree.pretty())
        
def processInstance(data: Tree):
    name = str(next(data.find_data("instance_name")).children[0])
    instance = Instance(name)
    for statement in data.find_data("statement"):
        print(statement.pretty())
    
for instanceTree in tree.children:
    processInstance(instanceTree)