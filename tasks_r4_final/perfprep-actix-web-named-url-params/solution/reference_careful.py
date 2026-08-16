#!/usr/bin/env python3
import base64
import pathlib
import subprocess
import sys
import zlib

repo = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/actix-web")
patch = zlib.decompress(base64.b85decode("c-pmATT|OQ5Pr|E*e9?jj>9EfDsoaNlNP3zIRh<yICI9xwoE+ORw~JdGBp4FtR&kpA*3+S%p{SttJSW)-ES4ANdmpzRjPpYX{6Ghy&D$xrHJ~1{V17KzK{?;D(a*~%zgqLyrDZgVeI=GbbD`mYd?a`jg8&GpwsL1R#@(IyWLgR4-cWY>Fq*y(|ZGlhaD&-1F2#{?mD195z8{1oUz0M{5i&{8GJ6)%<J^DN|GxN3Z}eH*X-a~#_&8|NJ37ioP4I!N~AUIXoBl#_Fb7~vDRV21N}d%<i?zFKtzO`Mb$(qfuq@h@q25qr9Iyo?0DM)bRN=tn!$-u(=!_&R56&HEK7XBBriq8f}Bnr*DpmDBwRRJh7r)5dB8H3vqDMNZk=_&I@Is?;R7p}po&SL@a^mq;9eZ*eKFLg@dDH03gTN_P9yk_X6OlAvs=^&Z(&LWsw*bUHs9KwmLVhsRPJc!h95n+@ZfypSPlJIGj7i3+5o{-eI?Ce?LG>st8YwIS}ycP2%s!8HN+DM`6dui{HdZt+{Qw1F|z762o0Ot|43|hgdBBl2zh7zhv>uzx-kBMKl<F3M;8Q+Bqof}X|10VXrpfhcXRm)z|3qpXk80h_nDw2g6A5fp24ey(v+q`E{7>ad3Cv`FTm;aRd6{)Lxtj}N~>})#6b>!fusF%+t>a&06q~XeMP?m3KoHCP`Zy%qd4F3b&^UzoF+U59LY3KGb%uFxNNZiA$6U*mk^c;kcuN(K&We##hrKsLt{8g>DjJV+#C)DJG=XP)b|<N-;KBSHdk_UwRb5oS2D}WdrMi_P;QOhF~6x0saNhSpdO%T=CwJzX75!j4HZih@?9W!KqUmfXY7Wj?~thBJEPY#%hF&Y8ElvigLJ*K+wk;Rg)5%h=4q1_?)|yXuLFedVJ#5yg{yJF%d5$_&aAfwHDx#1Y4FDi52jR29PEA`=+P>+cq9occ1M_iCk@F<cBRj*$lh<P&CMQ9Sac2lEKN&YGnfCG!(ygrn&EkAfz#Xs`l23zvFc7RKlOF{$8%f9pX(MGQwCGyJbeXofyo~O;=<Y$Q;uGD7uFxowK`)l=ic+Oh~2jfTLtGT&@~(+g>$Y1rV1f9shR{4ozf^(x6aYUhv4s{uP4E$@fX*FUpev-jj(D89<yKVh#Hts;A3b=rNu+3J-23GeFHYrH4m>f#usS!fdMsPMId?398_OWnmzr3mKJ08PZuLnd0MqSU6k!EKJVR6uSRX_+2#1ux4;YP@${wj_narfi(du09&6w6kb3B+=z)C}xPH}w2pPWTwz6xw8I2tGU|HT&Z$FbY_C>Mw*xRp0r%5%7#S#ci{t>VR`;_Z#_bVN!6H>{lG$!C+=N+yG9t0!&x)^<$7@02>6-ox05uEk@y1Ur-Ff~I>a*&i+W|LmOOCw$swpE)%)UQ*#R9dtuL7TsCOZ%la;_(=<KerKR8~S?x2kHVo-2"))
subprocess.run(["patch", "-p1", "--forward", "--batch"], cwd=repo, input=patch, check=True)
