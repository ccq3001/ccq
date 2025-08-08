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

import sys
import inspect
import os
import traceback
from cadquery import exporters
import cadquery as cq
import argparse
from .shape3d import Render
from .tag import Tag
from .geom import Vec, Mtx3d

# Each part is printed with a particular given filter, the name is part of the cli
class Part(object):
    def __init__(self, name, **kwargs):
        self.name = name
        self.kwargs = kwargs


class Project(object):
    projects = {}
    def __init__(self, name, shape, parts=None, render=Render(), renderpart=None, **kwargs):
        self.name = name
        self.shape = shape
        if parts is None:
            parts=shape.find_tags()
            parts=[ str(p) for p in parts]
        self.parts = parts
        #self.parts=["green","yellow","blue"]
        self.kwargs = kwargs
        self.render = render
        self.renderpart = renderpart
        Project.projects[name] = self

    @staticmethod
    def show(so):
        p=os.environ.get("CQEDITOR_PROJECT")
        pr = Project.projects[p]

        shows=[]
        if len(pr.parts) == 0:
            render=pr.render.copy()
            render.preview=not "CQEDITOR_QUALITY" in os.environ
            render.show=True
            if "alpha" in pr.kwargs:
                render.alpha=pr.kwargs["alpha"]
            try:
                so(pr.shape.asy(render),name=p,options={})
                shows+=render.show_objects
            except Exception as e:
                print("Exception:",e)
                traceback.print_exc()
        for part in pr.parts:
            try:
                render=pr.render.copy()
                render.filter=Tag(part)
                render.preview=not "CQEDITOR_QUALITY" in os.environ
                render.show=True
                so(pr.shape.asy(render),name=part,options={})
            except Exception as e:
                print("Exception:",e)
                traceback.print_exc()
            shows+=render.show_objects
        if len(shows)>0:
            try:
                a=cq.Assembly()
                for s in shows:
                    c=cq.Color(1,0,0,0.5)
                    if "show_color" in pr.kwargs:
                        c=pr.kwargs["show_color"]
                        c=cq.Color(c[0],c[1],c[2],c[3])
                    a.add(s,color=c)
                so(a,name='SHOW')
            except Exception as e:
                print("Exception:",e)
                traceback.print_exc()

    @staticmethod
    def run(show_object=None):
        if len(Project.projects) == 0:
            print("No projects defined?")
            sys.exit(1)

        if os.environ.get("CQEDITOR_PROJECT") is not None:
            if show_object is None:
                caller_globals = inspect.currentframe().f_back.f_globals
                show_object = caller_globals["show_object"]
            Project.show(show_object)
            return
            
        if len(Project.projects) == 1:
            parser = argparse.ArgumentParser(description='Manage project '+list(Project.projects.keys())[0])
        else:
            parser = argparse.ArgumentParser(description='Manage projects in '+sys.argv[0].split("/")[-1])

        parser.add_argument('-v', '--verbose', action='store_true', help='verbose mode')
        parser.add_argument('-i', '--info', action='store_true', help='print information about the selected project')
        parser.add_argument('-c', '--cq', action='store_true', help='start CQ-Editor with the selected project')
        parser.add_argument('-Q', '--quality', action='store_true', help='when using CQ-Editor render not just the preview')
        if len(Project.projects) > 1:
            parser.add_argument('project', type=str, choices=list(Project.projects.keys())+['*'], help='select project')
        else:
            p=Project.projects[list(Project.projects.keys())[0]]
        parser.add_argument('part', nargs='*', help='project parts to print')
        args = parser.parse_args()

        if len(Project.projects) > 1:
            p=Project.projects[args.project]

        if len(Project.projects) == 1:
            args.project = list(Project.projects.keys())[0]

        if args.quality:
            os.environ['CQEDITOR_QUALITY'] = "true"

        if args.cq:
            os.environ['CQEDITOR_PROJECT'] = args.project
            print("starting CQ-Editor with project:",args.project)
            os.execvp('CQ-editor', ['CQ-cqeditor',sys.argv[0]])

        if args.info:
            print("Project:",p.name)
            print("Parts:"," ".join(sorted(p.parts)))
            sys.exit(0)

        if len(args.part) == 0:
            args.part = p.parts
            if len(args.part) == 0:
                args.part=[None]

        dirname=os.path.dirname(os.path.realpath(sys.argv[0]))
        for part in args.part:
            if part=="PREVIEW":
                continue
            p = Project.projects[args.project]
            if p.renderpart is not None and part in p.renderpart:
                render=p.renderpart[part].copy()
            else:
                render=p.render.copy()
            if part is not None:
                render.filter=Tag(part)
            # rotating after the fact for some reason does
            # not affect the generated stl file, so instead we rotate first

            shape=p.shape
            curmtx=shape._mtx
            rendernorm=render.plate.norm
            if rendernorm!=Vec(0,0,1):
                shape._translate(-render.plate.point)
                shape._rotate_v1v2(render.plate.norm,Vec(0,0,1))
                shape._translate(render.plate.point)
                render.plate.norm=Vec(0,0,1)
                #a.transformed(offset=render.plate.point.values)
            a = shape.wp(render)
            shape._mtx=curmtx
            render.plate.norm=rendernorm
            if part is not None:
                fn=dirname+"/"+p.name+"."+part+".stl"
            else:
                fn=dirname+"/"+p.name+".stl"
            if args.verbose:
                print("exporting:",fn)
            exporters.export(a, fn)
