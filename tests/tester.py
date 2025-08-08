import sys

if __name__=="__main__":
    sys.exit(0)

import math
import inspect
import re
import time
import traceback
import glob
import os
import random
from cadquery import exporters
import cadquery as cq
import argparse
from ccq.shape3d import Render
from ccq.tag import Tag

random.seed(1234)

_dirch= {
        -1: "n",
        0: "z",
        1: "p",
        }

def _toarray(s):
    """take an svg string, split it into numbers, create a sorted
    array for each prefix (M, L, etc) and return the result"""

    res={}
    repat=re.compile(r'([A-Z]*)(-?\d+(\.\d*)?)')
    for n in repat.finditer(s):
        p = n.group(1)
        v = float(n.group(2))
        if p in res:
            res[p].append(v)
        else:
            res[p]=[v]

    for p in res:
        res[p]=sorted(res[p])
    return res

errcnt=0
def comp_svg(f1, f2):
    """compare two svg files to check if all numbers in one are in the other,
       ignoring order"""
    s1=open(f1).read()
    s2=open(f2).read()
    a1=_toarray(s1)
    a2=_toarray(s2)

    if len(a1)!=len(a2):
        print(f1+": prefix mismatch:"+str(len(a1))+" != "+str(len(a2)),"names:",a1,a2)
        return False
    maxdiff=0
    error=0
    for p in a1:
        n1=a1[p]
        n2=a2[p]
        if len(n1)!=len(n2):
            print(f1+":",p,"len mismatch:",len(n1),len(n2))
            return False

        for i in range(len(n1)):
            if n1[i]!=n2[i]:
                diff=abs(n1[i]-n2[i])
                maxdiff=max(maxdiff,diff)
                if diff>0.00001:
                    global errcnt
                    if errcnt<5:
                        print(f1+":",p,i,"mismatch:",n1[i],n2[i])
                    errcnt+=1
                    error+=1

    if error>0:
        print(f1+": errors",error,"maxdiff",maxdiff)
    return error==0


    

    
renumb=re.compile(r'(\d+\.\d{5})\d*\b')
#a='<path d="X-8.1231597334,3.1989557340181443 8.966457,2.832193448'
#b=renumb.sub(r'\1',a)
#print(a)
#print(b)
#sys.exit(0)
def namefor(x,y,z):
    return _dirch[x]+_dirch[y]+_dirch[z]

class Tester(object):
    tests = {}

    def __init__(self, name, shape, renderings, render=Render(), plot=None):
        self.name = name
        self.renderings = renderings
        self.shape = shape
        self.render = render
        self.plot = plot
        Tester.tests[name] = self

    def _save_svg(self, x, y, z, focus, shape, filename):
        name=namefor(x,y,z)
        opt = {
                "projectionDir":(x,y,z),
                "focus": focus,
        }
        sys.stdout.write(name+"\b\b\b")
        sys.stdout.flush()
        #svg=exporters.getSVG(exporters.utils.toCompound(shape),opt)
        #svg=renumb.sub(r'\1',svg)
        #open(f'{filename}_{name}.svg','w').write(svg)
        cq.exporters.export(shape, f'{filename}_{name}.svg', opt=opt)
        
#        exporters.export(
#            shape,
#            f'{filename}_{name}.svg',
#            exportType='SVG',
#            opt=opt,
#            )

    def pictures_svg(self,wp,dirname,postfix='test',limit=None,verbose=False):
        sys.stdout.write("bbox     \b\b\b\b\b\b\b\b\b")
        sys.stdout.flush()
        start=time.time()
        s=wp.combine()
        bounding_box = s.val().BoundingBox()

        # moving to center
        s=s.translate((
            (bounding_box.xmin-bounding_box.xmax)/2,
            (bounding_box.ymin-bounding_box.ymax)/2,
            (bounding_box.zmin-bounding_box.zmax)/2))
        f=2*math.sqrt((bounding_box.xmax-bounding_box.xmin)**2+(bounding_box.ymax-bounding_box.ymin)**2+(bounding_box.zmax-bounding_box.zmin)**2)
        fn=f'{dirname}/{self.name}_{postfix}'

        if verbose:
            print("bbox in %.2fs: [%d/%d/%d] [%d/%d/%d]"%(time.time()-start,
                  bounding_box.xmin,bounding_box.ymin,bounding_box.zmin,
                  bounding_box.xmax,bounding_box.ymax,bounding_box.zmax))
        sys.stdout.write("writing ")

        start=time.time()
        cnt=0
        for x in range(-1,2):
            for y in range(-1,2):
                for z in range(-1,2):
                    if (x!=0 or y!=0 or z!=0) and (limit is None or namefor(x,y,z) in limit):
                        cnt+=1
                        self._save_svg(x, y, z, f, s, fn)

        sys.stdout.write("\b\b\b\b\b\b\b\b           \b\b\b\b\b\b\b\b\b\b\b")
        if verbose:
            print("wrote %d files in %.2fs"%(cnt,(time.time()-start)))
        sys.stdout.flush()

    @staticmethod
    def show(so):
        p=os.environ.get("CQEDITOR_PROJECT")
        for name in p.split():
            pr = Tester.tests[name]
            render=pr.render
            #render.debug=True
            if render.verbose:
                print("Rendering:",pr.shape)
            try:
                so(pr.shape.asy(render),name=name)
            except Exception as e:
                print("Exception:",e)
                traceback.print_exc()

    @staticmethod
    def run(show_object=None):
        if len(Tester.tests) == 0:
            print("No tests defined?")
            sys.exit(1)

        if os.environ.get("CQEDITOR_PROJECT") is not None:
            if show_object is None:
                caller_globals = inspect.currentframe().f_back.f_globals
                show_object = caller_globals["show_object"]
            Tester.show(show_object)
            return
            
        parser = argparse.ArgumentParser(description='Run various tests in '+sys.argv[0].split("/")[-1])

        parser.add_argument('-v', '--verbose', action='store_true', help='verbose mode')
        parser.add_argument('-d', '--debug', action='store_true', help='debug mode')
        parser.add_argument('-s', '--stl', action='store_true', help='store stl file')
        parser.add_argument('-i', '--info', action='store_true', help='print information about the selected project')
        parser.add_argument('-c', '--cq', action='store_true', help='start CQ-Editor with the selected project')
        parser.add_argument('-a', '--all', action='store_true', help='create all svg files')
        parser.add_argument('-k', '--keep', action='store_true', help='do not delete test svg files')
        parser.add_argument('-2', '--plot', action='store_true', help='use plot to show 2d data (only works for some tests)')
        if len(Tester.tests) > 1:
            parser.add_argument('tests', nargs='*',
                                help='select project(s): '+', '.join(Tester.tests.keys()))

        args = parser.parse_args()
        args.verbose = args.verbose or args.debug
        if not hasattr(args,"tests"):
            args.tests = None
        if args.tests is None or len(args.tests) == 0:
            args.tests = list(Tester.tests.keys())

        if args.cq:
            os.environ['CQEDITOR_PROJECT'] = " ".join(args.tests)
            print("starting CQ-Editor with tests:",args.tests)
            os.execvp('CQ-editor', ['CQ-cqeditor',sys.argv[0]])

        if args.plot:
            for t in args.tests:
                p = Tester.tests[t]
                print("plotting",p.name)
                if p .plot is not None:
                    p.plot.plot()
            sys.exit(0)


        if args.info:
            print("tests:",p.name)
            sys.exit(0)

        dirname=os.path.dirname(os.path.realpath(sys.argv[0]))
        testdir=dirname+"/out"
        dirname+="/references"
        if not os.path.exists(dirname):
            os.mkdir(dirname)
        if not os.path.exists(testdir):
            os.mkdir(testdir)
        passed=0
        failed=0
        for t in args.tests:
            error=0
            p = Tester.tests[t]
            if args.verbose:
                print("")
                print("***********************************************************************")
                print("\x1b[1m%s:\x1b[0m" % p.name)
                print(p.shape)
            else:
                sys.stdout.write("\x1b[34m[TESTING]\x1b[0m: \x1b[1m%s:\x1b[0m ... " % p.name)

            if p.render is not None:
                render=p.render.copy()
                render.verbose=args.verbose
            else:
                render=Render(verbose=args.debug)
            sys.stdout.write("rendering\b\b\b\b\b\b\b\b\b")
            sys.stdout.flush()
            start=time.time()
            render.clear()
            #print("calling wp on",p.shape,"WITH",render.current_mtx)
            wp = p.shape.wp(render)
            if args.stl:
                exporters.export(wp, f'{testname}/{p.name}.stl')
            end=time.time()
            if args.verbose:
                print("render time:",end-start)

            if render.renderings!=p.renderings:
                print("\b\b\b\bexpected",p.renderings,"but got",render.renderings,"renderings")
                error+=1
            sys.stdout.flush()

            defaultsvg = None
            if not args.all:
                defaultsvg = set(["pzz","nnn"])

            refs=glob.glob(f'{dirname}/{p.name}_ref*.svg')
            if len(refs)>0 and not args.all:
                defaultsvg=[x[-7:-4] for x in refs]

            p.pictures_svg(wp,testdir,limit=defaultsvg,verbose=args.verbose)
            if len(refs)==0:
                # by default we only keep two files for reference, that should cover
                # ecverything. If necessary more can be renamed manually
                os.rename(f'{testdir}/{p.name}_test_pzz.svg',f'{dirname}/{p.name}_ref_pzz.svg')
                os.rename(f'{testdir}/{p.name}_test_nnn.svg',f'{dirname}/{p.name}_ref_nnn.svg')
                if args.verbose:
                    print("created reference files pzz and nnn")
            else:
                st=time.time()
                sys.stdout.write("checking\b\b\b\b\b\b\b\b\b")
                for ref in refs:
                    tname=testdir+"/"+os.path.basename(ref).replace("_ref","_test")
                    if not comp_svg(ref,tname):
                        print("\x1b[1;31m"+ref+" is different from "+tname+"\x1b[0m")
                        error+=1
                sys.stdout.write("         \b\b\b\b\b\b\b\b\b\b")
                if args.verbose:
                    print("checked %d reference files in %.2fs"%(len(refs),time.time()-st))
            
            if error==0:
                passed+=1
                print("\r\x1b[32m[SUCCESS]\x1b[0m: \x1b[1m"+p.name+"\x1b[0m in %.2fs"%(time.time()-start))
            else:
                failed+=1
                print("\r\x1b[31m[FAILED]\x1b[0m : \x1b[1m"+p.name+"\x1b[0m in %.2fs"%(time.time()-start))

        print("")
        if failed==0:
            print("\x1b[32mALL TESTS PASSED\x1b[0m")
            sys.exit(0)
        else:
            print("\x1b[1;31m"+str(failed)+" TEST(S) FAILED\x1b[0m")
            print("\x1b[1;32m"+str(passed)+" TEST(S) PASSED\x1b[0m")
            sys.exit(1)


