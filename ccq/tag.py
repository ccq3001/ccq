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

from abc import ABC, abstractmethod
from typing import Set, Union


class TagSet:
    """
    This class manages a collection of tags.
    """
    def __init__(self, *tags):
        self.tags=set()
        self.add(*tags)

    def copy(self):
        return TagSet(*self.tags)

    def add(self,*args):
        """ add a tag, either str, Tag or list/set """
        for t in args:
            if type(t)==str:
                self.tags.add(Tag(t))
            elif type(t)==Tag:
                self.tags.add(t)
            else:
                print("t:",type(t),t)
                for tg in t:
                    self.add(tg)


    def remove(self,*args):
        """
        Removes a single tag from the set.
        """
        for t in args:
            if type(t)==str:
                self.tags.discard(Tag(t))
            elif type(t)==Tag:
                self.tags.discard(t)
            else:
                for tg in t:
                    self.remove(tg)


    def __len__(self):
        return len(self.tags)

    def __iter__(self):
        return iter(self.tags)

    def __contains__(self, tag):
        if type(tag) == str:
            return Tag(tag) in self.tags
        elif type(tag) == Tag:
            return tag in self.tags
        else:
            return ValueError("Invalid tag type")

    def __and__(self, other):
        if type(other) == TagSet:
            return TagSet(*self.tags & other.tags)
        else:
            return TagSet(*self.tags & TagSet(other).tags)

    def __or__(self, other):
        if type(other) == TagSet:
            return TagSet(*self.tags | other.tags)
        else:
            return TagSet(*self.tags | TagSet(other).tags)

    def __iadd__(self, other):
        if type(other) == TagSet:
            self.tags |= other.tags
        else:
            self.tags.add(other) 
        return self

    def __isub(self, other):
        if type(other) == TagSet:
            self.tags -= other.tags
        else:
            self.tags.remove(other) 
        return self

    def __add__(self, other):
        if type(other) == TagSet:
            return TagSet(*self.tags | other.tags)
        else:
            return TagSet(*self.tags | TagSet(other).tags)

    def __sub__(self, other):
        if type(other) == TagSet:
            return TagSet(*self.tags - other.tags)
        else:
            return TagSet(*self.tags - TagSet(other).tags)

    def __xor__(self, other: 'TagSet'):
        if type(other) == TagSet:
            return TagSet(*self.tags ^ other.tags)
        else:
            return TagSet(*self.tags ^ TagSet(other).tags)

    def __eq__(self, other):
        return self.tags == other.tags

    def __ne__(self, other):
        return self.tags != other.tags

    def __repr__(self):
        return str(self.tags)


class Expression(ABC):
    """
    Abstract base class for expressions.
    """
    @abstractmethod
    def ev(self, tag_set: TagSet):
        pass

    def __and__(self, other: 'Expression') -> 'And':
        return And(self, other)

    def __or__(self, other: 'Expression') -> 'Or':
        return Or(self, other)

    def __xor__(self, other: 'Expression') -> 'Or':
        return XOr(self, other)

    def __invert__(self) -> 'Not':
        return Not(self)


class Tag(Expression):
    """
    Represents a single tag.
    """
    def __init__(self, name):
        if type(name) == Tag:
            self.name = name.name
        else:
            self.name = name

    def ev(self, tag_set: TagSet) -> bool:
        return self in tag_set

    def __repr__(self):
        return self.name

    def __hash__(self):
        return hash(self.name)

    def __eq__(self, other):
        return self.name == other

    def __lt__(self, other):
        return self.name < other.name

    def __le__(self, other):
        return self.name <= other.name

    def __eq__(self, other):
        return self.name == other.name

    def __ne__(self, other):
        return self.name != other.name

    def __gt__(self, other):
        return self.name > other.name

    def __ge__(self, other):
        return self.name >= other.name

Tag.PREVIEW = Tag("PREVIEW")
Tag.PCB = Tag("PCB")

class And(Expression):
    """
    Represents a logical AND operation.
    """
    def __init__(self, left: Union[Expression, Tag], right: Union[Expression, Tag]):
        self.left = left
        self.right = right

    def ev(self, tag_set: TagSet) -> bool:
        return self.left.ev(tag_set) and self.right.ev(tag_set)

    def __repr__(self):
        return f'({self.left} & {self.right})'


class Or(Expression):
    """
    Represents a logical OR operation.
    """
    def __init__(self, left: Union[Expression, Tag], right: Union[Expression, Tag]):
        self.left = left
        self.right = right

    def ev(self, tag_set: TagSet) -> bool:
        return self.left.ev(tag_set) or self.right.ev(tag_set)

    def __repr__(self):
        return f'({self.left} | {self.right})'


class XOr(Expression):
    """
    Represents a logical OR operation.
    """
    def __init__(self, left: Union[Expression, Tag], right: Union[Expression, Tag]):
        self.left = left
        self.right = right

    def ev(self, tag_set: TagSet) -> bool:
        return self.left.ev(tag_set) or self.right.ev(tag_set)

    def __repr__(self):
        return f'({self.left} | {self.right})'


class Not(Expression):
    """
    Represents a logical NOT operation.
    """
    def __init__(self, expr: Union[Expression, Tag]):
        self.expr = expr

    def ev(self, tag_set: TagSet) -> bool:
        return not self.expr.ev(tag_set)

    def __repr__(self):
        return f'(~{self.expr})'


# Example Usage
if __name__ == "__main__":
    # Create a TagSet
    tag1 = TagSet('a', 'b', 'c')

    assert 'a' in tag1
    assert 'd' not in tag1

    tag2 = TagSet('a', 'c', 'd')

    assert tag1 != tag2
    assert tag1 == tag1

    tag3 = TagSet(tag1)
    assert tag3 == tag1

    assert (tag1 & tag2)==TagSet('a', 'c')
    assert (tag1 - tag2)==TagSet('b')
    assert (tag2 - tag1)==TagSet('d')
    assert (tag1 | tag2)==TagSet('a', 'b', 'c', 'd')
    assert (tag1 + tag2)==TagSet('a', 'b', 'c', 'd')
    tag1+='z'
    
    assert tag3 != tag1

    print("TT:",Tag('d'))
    print("TT:",~Tag('d'))

    assert ((Tag('a') & Tag('b')).ev(tag1))
    assert not ((Tag('a') & Tag('b')).ev(tag2))

    # Evaluate the expression against the TagSet
    result = expression.ev(tag1)
    print(f"Expression: {expression}, Result: {result}")

