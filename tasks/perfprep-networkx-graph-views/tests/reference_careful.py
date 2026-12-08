#!/usr/bin/env python
from __future__ import print_function
import base64
import gzip
import os
import sys

VIEWS_PAYLOAD = 'H4sIAAZcX2oC/+1cTW/bOBC9+1cQBgpIiNfd7rGAb+0CwW6bwxa9BIUg20yiriwZEt1u/v1ySEoiKVKivmw5TQ6pIpLDITnzZt5I6nK5/Dv6gVGGw/1vaRI/o8csPD6hHxH+maOHNENJusf5CuH9I/wTJnu0x48Zxvl6uVwuSPb8foHoz0OWHtAujWO8I1Ga5Otwu0PR4ZhmBH0Kj8coeVyhfzBZ4P92+EjQLWv6mGVpZhZgHLxY7OIwz9FnqtRXqqInt/pcUBDkcUryIEAb5C0Dpv9y5fM2mCWICM7CbYxph5yEJNodMHlK915OZSxYvz1+oHKiJCJBQG/HDyu+L2IK+IG7ay6dymGta/hLFhDjRIyXBmaYnLIE0TZPkqFOTBW0DoRG68hHTGj7odQaetRFSKPv4fc3WcQuTUgYJXmLDLiLIkWWIiWM41LCPiTh5s8wzvEKmsNTTDaf00SWGj2wXijKEetYtWh663qAKXygI5k5SMrwWcv5lF3K8NG+v8s3ufcm85foDRLyAmZ0QUCvkvCAg2CF4ignfLyvGGWpSZs9omUA+vELruJysI1KC2/ZbtV6+empbew0NkyW3sJFQiO/ms7khRKVRt3spe4qhuFfspPb6DV4Vu75lZRqJ5Sd0dfteTCegichWb6mLuqppukrszMwFMArxmh+Vini7vlczsbg+tKWSCdf7Cuimqi3rfvFpliYbrI1V1JW6nb5jegDi1JxwqCl7fwOOkIVXcq4Vfzw3f4RxidwORhqAyC+bWiz4b3LbiKweV+ej5jFtRX6Ch3E9V/4mV35Rl3ZKqaHqLsT+UgDeTNCsVjGgCncf99HuxGAyRw8eaohgqfWJqYuQ2t+2u1ccSY/HTzAmmSb5T73pa3sREL2mp2f7kdmIKoc0ixKeKR6tmJm6A2j3tfc/DnC8R55peBmT4AUTJrBYsIw4Yb1NdmZUEdRXsOBce1YhyVtEVadlUxFUfSe9v5mTTWS7SnZPbFw55p38CGAJdDGU1z30OIb8zPhaFpiwky50FFPUM6QoZS+L+GACQOmdGT6d6sfk5SEMQBMZ0cuJMRpesyFhHeu3suMQaS1bMpaIOeK3XDxPnr7Fv3Rjh05xgmLvMTzJwYUZs0gmHCJOKn3MQOP3Arj6DntWfsLxKQ5AkYPtBBOfZvMwa2PGd5fOoxuM5H2TheAaOgxMOYZ2hO3in4WpQcvh0yRi5yI1ipqu+9suxGLjd8I0aMwYMYzAjBU3fgLTSS96rRGtQXjyVcJceEvNsJZ9eRGayea4FyihsUUCGTyy+6o+Ulb+s1jLjhU4eSD2H4b0bbhinQYZlCRCDb0MgNQe73BLa6ySBY3lh5sgoSeJnl5NxHG+kOHEC8OuTpakWUqSWYJHRqUtEWlczkPxXM336Edx3adDknizB2iTNxsaSbYUpSc8C/mTU25tJK0zd1NIKlz8xPoeR5HeTlBokpXB5p1IWiAWWsizEFC2O4n+mckVxJbaUf3/M+lvPcvfnaqCpgWDqNgfHmmZ6oFrtRZrZYk9IOOMMAVk2jfkfg6k9VA2oVy1vrcZauJRu1bSor3dEgPWgfHM5zisTvcNFyeSJk5n+yYZWjRopGVBsLkVm8vXV33/WuoHg7BiSagMNUai2qliIWuWGGc+kqqka6Q5lqbdIK+BvhzrGRepXOP79lS9fDSvj19CXGS6FulTnr0nSBalfXHFxKtNB40ikmPVL6EOc5bx3Q4nOlqmuw4N0yH12rnZaud4iiqczkHxaXzMDR2BUeJFIuh9iHu3Nge10EA2xggs41FoQ4MWppOm6/g0sW01uESxTZUmGzaNa2/eAnJxsQ7r4QJ7L8SPnzcInE9mzFB92u5eKRy8bwRZVAp+RWOflE4cqiym1LMOePMddXbX9MUA//TccFe5O+LC8p8PXFBf2JwGVzQVtILFyoZZZoinP9D9IF9qMS8Pt1+x7tWGgjcgV2Ae3FiWH6t8RNHj09AAruwOz6oO4kDRdRXn9V20E+tmzR+liS5v3B8leVDTY4xfbap0rdMqlS+GiqWX7hVH8xbIE2fyPth/eynesdVfZdJnsS/5zK/tdQyinVslHX1qWE0aVZULIRuXT7WKDda1q86DG4claVoL0sK46gspf6hh5igKSKxj3WocB8KzPQaBNWDErDfCgC42BV6xwvf1bcrwN7Lwjm6qfm2mxgWHksx/nSfHXXcf/vOd9zzIsYXe188RahOQNyxP6swfJZnSyXqMtxPk+vReKYdDlWX1pzTqGdZoH2F9TLw96hhTwHh8NiqAcHrzWcH8EGIxLK4BkRyRxz+pv8N8t7pj7/40n7vC0HqszuDuUqP7XRBFk0GAwk9djOOdEeLqvBQ27yyqdL7guBRatOMHdWCWo/EYX2t6HGb9MWP8fxmUKQ2PiDu4xlDbXrMECgHvK72aV18E6+YIjDdncjlbWs4Js/BtuyJ16D06gK2ZUqh+iQ9EatmXcS+zsNCvPpLPMUj/FZSUQQl83CdTHRKK4w6LFqPHYb150FGzbtOOn/2Y3aiZjtwSSnazaHdI6dPlBpWtUDDDczdwoZO3gPO6mCm3Xllc1fA5vh/D2V8/7LlRUrJeYQQymX0NyrbaKEyfaulK5p0tvGF5VVN44bcbPrkDbV0SgephXHn5kFNu4KwIzlkBFFhvQbjmAXttS9sFDD3OhqUmYlbLcr4KvI4dHs41M+AeHcGOBfu5IxMTbg0ExJ/PenWhTKeuxOZkyf0LhO8WE8Yq+TQjb5cO/Ho4An/A3FJo+mBVAAA'


def replace_method(path, name, replacement):
    with open(path) as stream:
        text = stream.read()
    marker = '    def %s(' % name
    start = text.index(marker)
    next_def = text.find('\n    def ', start + 1)
    if next_def < 0:
        raise RuntimeError('cannot replace %s in %s' % (name, path))
    text = text[:start] + replacement.rstrip() + '\n\n' + text[next_def + 1:]
    with open(path, 'w') as stream:
        stream.write(text)


def add_import(path, old, new):
    with open(path) as stream:
        text = stream.read()
    if new not in text:
        text = text.replace(old, old + new)
    with open(path, 'w') as stream:
        stream.write(text)


def apply(repo):
    classes = os.path.join(repo, 'networkx', 'classes')
    with open(os.path.join(classes, 'views.py'), 'wb') as stream:
        stream.write(gzip.decompress(base64.b64decode(VIEWS_PAYLOAD)))

    path = os.path.join(classes, 'graph.py')
    add_import(path, 'from networkx.utils import pairwise\n',
               'from networkx.classes.views import NodeView, EdgeView, DegreeView\n')
    replace_method(path, 'nodes', '    @property\n    def nodes(self):\n        return NodeView(self)')
    replace_method(path, 'edges', '    @property\n    def edges(self):\n        return EdgeView(self)')
    replace_method(path, 'degree', '    @property\n    def degree(self):\n        return DegreeView(self)')

    path = os.path.join(classes, 'digraph.py')
    add_import(path, 'from networkx.classes.graph import Graph\n',
               'from networkx.classes.views import (OutEdgeView, InEdgeView, DiDegreeView,\n'
               '                                    InDegreeView, OutDegreeView)\n')
    replace_method(path, 'edges', '    @property\n    def edges(self):\n        return OutEdgeView(self)\n\n    @property\n    def out_edges(self):\n        return OutEdgeView(self)')
    replace_method(path, 'in_edges', '    @property\n    def in_edges(self):\n        return InEdgeView(self)')
    replace_method(path, 'degree', '    @property\n    def degree(self):\n        return DiDegreeView(self)')
    replace_method(path, 'in_degree', '    @property\n    def in_degree(self):\n        return InDegreeView(self)')
    replace_method(path, 'out_degree', '    @property\n    def out_degree(self):\n        return OutDegreeView(self)')

    path = os.path.join(classes, 'multigraph.py')
    add_import(path, 'from networkx.classes.graph import Graph\n',
               'from networkx.classes.views import MultiEdgeView, MultiDegreeView\n')
    replace_method(path, 'edges', '    @property\n    def edges(self):\n        return MultiEdgeView(self)')
    replace_method(path, 'degree', '    @property\n    def degree(self):\n        return MultiDegreeView(self)')

    path = os.path.join(classes, 'multidigraph.py')
    add_import(path, 'from networkx.classes.multigraph import MultiGraph\n',
               'from networkx.classes.views import (MultiOutEdgeView, MultiInEdgeView,\n'
               '                                    DiMultiDegreeView, InMultiDegreeView,\n'
               '                                    OutMultiDegreeView)\n')
    replace_method(path, 'edges', '    @property\n    def edges(self):\n        return MultiOutEdgeView(self)\n\n    @property\n    def out_edges(self):\n        return MultiOutEdgeView(self)')
    replace_method(path, 'in_edges', '    @property\n    def in_edges(self):\n        return MultiInEdgeView(self)')
    replace_method(path, 'degree', '    @property\n    def degree(self):\n        return DiMultiDegreeView(self)')
    replace_method(path, 'in_degree', '    @property\n    def in_degree(self):\n        return InMultiDegreeView(self)')
    replace_method(path, 'out_degree', '    @property\n    def out_degree(self):\n        return OutMultiDegreeView(self)')


def main():
    repo = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
    apply(repo)
    print('applied careful graph-view reference to ' + repo)


if __name__ == '__main__':
    main()
