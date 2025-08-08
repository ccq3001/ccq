# CCQ 
# Copyright (C) 2025 CCQ @ Mensus.net
#
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software
#  Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA  02111-1307  USA
#

import functools
import inspect
import math

def delegate_methods_from(cls, to):
    """
    A decorator that adds all methods from the `to` class to the `cls` class.
    Methods will delegate their calls to an instance variable specified by `to`.
    """
    def wrapper(obj):
        for name, method in vars(to).items():
            if callable(method) and not name.startswith('_') and hasattr(to, "_"+name):
                def make_delegated_function(method):
                    return lambda self, *args, **kwargs: self._delegate_method(method, *args, **kwargs)
                if not hasattr(obj, name):
                    setattr(obj, name, make_delegated_function(getattr(to, "_"+name)))
        return obj
    return wrapper


def expose_function(cls):
    """
    Decorator to be used on a class. It automatically exposes functions
    that start with an underscore as public methods without the underscore.
    """
    def create_wrapper(original_func, original_name):
        @functools.wraps(original_func)
        def wrapper(self, *args, **kwargs):
            return getattr(self.copy(), original_name)(*args, **kwargs)
        return wrapper

    for name, method in list(cls.__dict__.items()):
        if callable(method) and name.startswith('_') and not name.startswith('__'):
            public_name = name[1:]  # Strip leading underscore to make public name
            if not hasattr(cls, public_name):  # Check if the public alias already exists
                setattr(cls, public_name, create_wrapper(method, name))

    return cls

def pass_all_arguments(cls,init):
    #print("pass_all_arguments: init", init)
    @functools.wraps(init)
    def wrapper(self, *args, **kwargs):
        #print("wrapper: init", init)
        #print("wrapper: cls", cls)
        #print("wrapper: self", self)
        #print("wrapper: class", self.__class__)
        #print("wrapper: bases", self.__class__.__bases__)
        #print("wrapper: prog", getattr(self, '__init__'+cls, None))
        # Get the full argument specification of the original __init__
        spec = inspect.getfullargspec(init)

        # Create a dictionary of argument names and their corresponding values
        arg_values = {}
        if spec.args:
            arg_values.update(zip(spec.args[1:], args))  # Exclude 'self'
        if spec.defaults:
            default_values = dict(zip(spec.args[-len(spec.defaults):], spec.defaults))
            arg_values = {**default_values, **arg_values}

        # Update the dictionary with the keyword arguments passed to __init__
        arg_values.update(kwargs)

        # Call the base class __init__ only if it's not the Base class itself
        #super(self.__class__,self).__init__(self, **arg_values)
#        if self.__class__.__bases__:
#            base = self.__class__.__bases__[0]
#            if base is not object and hasattr(base, '__init__'):
#                print("wrapper. base:", base, base.__init__)
#                base.__init__(self, **kwargs)

        # Call the original __init__ function
        #print("Calling:", self.__init__orig__)
        #print("arg_values:", arg_values)
        at=getattr(self.__class__,"__init__"+cls)
        #print("at:", at)
        #print("at:", at, getattr(at,"_cLs"))
        mycls=getattr(at,"_cLs")
        #print("mycls:", mycls.__bases__)
        if mycls.__bases__[0]==object:
        # Call the original __init__ function
            super(mycls, self).__init__()
        else:
            super(mycls, self).__init__(**arg_values)
        at=getattr(self,"__init__"+cls)
        #print("at: args=",args,"kwargs=",kwargs)
        at(*args,**kwargs)
        #init(self, *args, **kwargs)

    return wrapper

class BaseMetaclass(type):
    def __new__(cls, name, bases, attrs):
        # Apply the pass_all_arguments decorator to the __init__ method
        # only if the class directly inherits from Base and not Base itself
        #print("BaseMetaclass __new__ cls:", cls)
        #print("BaseMetaclass __new__ name:", name)
        #print("BaseMetaclass __new__ bases:", bases)
        #print("BaseMetaclass __new__ attrs:", attrs)
        if '__initsig__' in attrs:
            #print("__init__")
            base_init = attrs['__initsig__']
            #print("base_init", base_init)
            #if not getattr(base_init, '_is_decorated', False) and 'Base' in [base.__name__ for base in bases]:
            attrs['__init__'+name] = base_init
            attrs['__init__'] = pass_all_arguments(name, base_init)
            #attrs['__init__']._is_decorated = True
        sp = super().__new__(cls, name, bases, attrs)
        if '__init__'+name in attrs:
            attrs['__init__'+name]._cLs = sp
            #print("attrs['__init__'"+name+"]=", attrs['__init__'+name])
            #print("attrs['__init__'"+name+"]=", attrs['__init__'+name].__qualname__)
        return sp

class CTXExitCallback:
    def __init__(self, exit_action):
        self.exit_action = exit_action

    def __enter__(self):
        pass

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.exit_action()

def to_python(o):
    """return string with python code"""
#    if type(o)==str or type(o)==int or type(o)==float or type(o)==bool:
#        return repr(o)
#    if type(o)==list:
#        res="[ "
#        for v in o:
#            res+=repr(v)+", "
#        res=res[:-2]+" ]"
#        return res
#    print("CCC:",o.__class__.__name__)
#    if o.__class__.__name__=="numpy.array":
#        return repr(o.tolist())
#    if o.__class__.__name__=="numpy.ndarray":
#        return repr(o.tolist())
#    if type(o)==np.ndarray:
#        return repr(o.tolist()) #o.tolist()
#    if isinstance(o,object):
        #print("T:",str(type(o)))
    res=o.__class__.__name__+"("
    for a in dir(o):
        if a.startswith("__"):
            continue
        if hasattr(o.__class__,a):
            continue
        k=getattr(o,a)
        if callable(k):
            continue

        n=a
        if n[0]=='_':
            n=n[1:]
        k=repr(k)
        if k[:6]=="array(":
            k=k[6:-1]
        res+=n+"="+k+","
    if res[-1]==",":
        res=res[:-1]
    res+=")"

    return res
#    else:
#        return repr(o)

_math_ns= None

def _get_math_ns():
    """
    Evaluate a string expression with all math functions and constants available.

    Args:
        expr_str: String expression to evaluate
        variables: Dictionary of variable values

    Returns:
        The result of the evaluated expression
    """
    global _math_ns
    if _math_ns is not None:
        return _math_ns.copy()
    _math_ns = {}
    # Create namespace with all math module items

    # Add all functions from math module
    for name, obj in inspect.getmembers(math):
        # Include both functions and constants
        if not name.startswith('_'):  # Skip private attributes
            _math_ns[name] = obj
    return _math_ns.copy()

def eval_math(expr_str, variables={}):
    if type(expr_str)!=str:
        return expr_str
    ns=_get_math_ns()
    # Add user variables
    vv={}
    for v in variables:
        if type(variables[v])==str:
            vv[v]=variables[v]
        else:
            ns[v]=variables[v]

    safe_globals = {"__builtins__": None}


    while True:
        try:
            return eval(expr_str, safe_globals, ns)
        except:
            pass
        curlen=len(vv)
        changed=False
        for v in list(vv.keys()):
            try:
                res=eval(vv[v], safe_globals, ns)
                ns[v]=res
                del vv[v]
                changed=True
            except:
                pass
        if len(vv)==curlen:
            raise ValueError("Could not evaluate math expression: "+expr_str+" with "+str(variables)+" variables")

    # Evaluate with math-enriched namespace
    return eval(expr_str, safe_globals, ns)

