#!/usr/bin/env python3
import base64
import pathlib
import subprocess
import sys
import tempfile
import zlib

VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
RUST = zlib.decompress(base64.b85decode('c-p;MZBN@u7XHq!m}aHO)*92^)$Xz`$rYET7j!8>33PW=Ro29w5DUjP_L#ti{P#U)W^9ig8wjl~QZcq?&g*mD#?3QEGVVLhdXK=*EKbvS<v72It0kU!aTqd>2XT}+&MD0nUuYuVEZ_!q;xmijZ<cQ4n}kMz2d_NJy@i`ct03|%a-3x><=5hFO6N>1&K@IJOL@E$dyd5)*IDpCW|48~vowfqVCm-L-d+ykQjq1rU9njuwEyThJa%V~oMn<G1Nl?OxlY61S;SI`;*ao|lAQCzai*N|JUfYfCZED?ZV{jiq9zHb1gj?OE*FpGO_qQem=wl?KRFp)TuuJ#o{X<At{jr1)MP+@`TIXUs`r=2ljASV_aDmFpU$RNljD=C@uay%BTV*nGR4-D@fUb{HXUEMSErNF^mKgwNn`QLVX<)ZpUct7)##IZaeVf5<W~Ep)$+f&|N18gwU>cS0+0MQo=nF7E=1B?0!y_!$BEd=cyE3z_MKggChq0+`S}i8_x|z?oqW%XPi&UoSY&i(kxQELfQF+x^E=Q^a}O+;#xwQ@do-pTA%Q!CWfBVHk$Ie!3y8$UJQ4^!I&~B{hekhR;oKr9EOSVInR9Y#s^tQT@Y;TF<2FMq0w(x;v$s*qWMmwHNW%`EGKM58lk5*k9~Nsobko{%h5<r--}q30-Ek%?qz}wj-0`O`MXRJyMmdS|h{K*U&I%?$1c-NJSl=@Usk4a3`2NT!q_v2$;m|5IYoP?%pp#exi&^H7ugq(sA+(%=e43W>wva_pumh094S<1Rf);hlB40=XsW5AcF#IuLxM&GD+7<%9P)hv34dL3-1LFka{|IFQYXFI%CTRn*uXl;?h)~cLJWZugAqb+}U4Y6O7K~iwH7Sv}8*U*`60P=|m8pQPGNvI2cDO`Q3>hbA3AF_*_Z0!L3i!hHXhOY!KN?!1QQDygAV;$Y_)Xs1b~8z7@)n*=atN7H5CbSIDSv15@(6OazZTRsJ=3&E`Rbv1T83F0cP;hp!1%V6=Y0oHMNL^aqD$Sr(x`<^jk-vty`+ipB*;FIHukovpx{PHK4lr>u7?n3De{qoYl$I)NMOeMZUi=A`|JkAH;;fTXc~t~J1A&*$d3wCii=sGNC(l1f~-E^N0~;2TT_#d<%WntLU$|Nm7uK<hNRHNeMP+TEfSamQOQsvRIb1uTPBkFvpJaEcrtD=7+mv-9F+;0W_t1-I*v-zu+$_2shLeP7v37C7UscR%3=qZ8^sYb^l+6%;CUJmXfHJMMe!=y7qSy&ax$ku2x{_}ppayZ3=tm{tBr=p(uiP#8ZyF|`bHNjKv=oy-QbzBuPM+Xd`-EY&!`V7EEAdrSsa1Gu<|UyA&z7<Sc}WXBJ3dnm@|K{?q<E|mE@}kd;v=yP1!sT-Lej;F7&9G_l7#q^kP$m;A`LqMr^ROZx}b~0C@u(6wx05L_uLkNEF+Ktv%x|XlPf2J$Q`ysLBGoxQIjFA#1g0GhDYZ?Z(0Q)-VL3tU_*6Bu<KR0@l@e9*J>;hHioYFj98s=*_xFZF;}nsD_ZR!Ga1zvJX`vz#D)KPAO2i;L@{5kA{KAdMyh$qf1<nGQU?OM8Se4Zl0o(mN@=^QSWTHcfq1A){0)Xq+z(vX$q(U0)2R>g9r=&%ONKX30$r6IeJCRHR6?Wm9D1f^jHdpnX>errDEU#@Z*3~VG*^L;}Kblt0<Au10`aV4kg?%pY+7kba22PDD-R0#&PKYjgTFH2@cR+*@3jyHl%i!bCt%?jqug=<Q!yGB2@vhsZ5Sh-f44@0!n!r)-Rubt2{o7XFaHbm4|0x4hZ<JXB4^dPjnlyec5k?Azte^)J%B}wf=d26XHt86*6sk4&>ePQ!_ZeHR9}hRqwIHfo->Ee8;(n`6!C>o5d((SgJC)>+Rb0mO++5awSj(AxoFOAl`yTH!=ZKsk)(<2zoze*?tuBefAJ!RoFkH1PB)AsmDN>&)9&NKO%n~iPVi%RuJtHUtH>B0oW$?RRJ{G^-K(gNCR)jEZkn_JHoc-#Tl>AppS(zahK)Z?1;q{U4%t2NFbUs(Kr}IBy9)mt4%Dnw2&;uwh}pRLb*6zNVz(Hfz~PV)!%ZM79<*F3%5anlkaL}t2QwS!nVyKy`{muVpI}Yp<f2;!FpXxDjPjMi#^52sX99s-GQ-ebc-p|a3SS9jh9AS0_t_ln(fmbdaF%*ZJyIbhvhY(!sOFE@YFA@<Bx1eis7kjOo|5pl*VxNtJV*I;{m0va$f@mFt8o!t?nWS{f?!FmVOGTZK4VGGiX%DfiUGR<nwzd!&T8cPKrLKJ}qr6EPllCYUafW10%~)vBnD+x_eW(u}CtoSJsv_USMzQ79k1tzK!Jn%<44GIWq(=?95FFJEIxsdPtY8X8q9{tkKuJxsxgSm1|!#gP!#MbSp@zy@RUF?pdVHq}hR+9VBFZ*xIg_jY2+2!KN!3a4mK;PN^&_CDO0pw<<M?b}0nZkf5%C_D;6%?gHjoC@_$lVo{EJ_2i^&fRwIy>qBWxGF9LT(L6wL8H9a`-x9VJF$-l|C}!fz1kh{YV#}8uvS2AfIn>t>qm6)QV@1u<)fCcHx7cn&Ni&{AUDHmspmK*kfldahHT5;#q+p;osK1u2>9%_BuuK%6U;wOt>@taJd<BryG!48r_^(&T_!jf}YrR^zIiDZ8VVq@;P-*IxHM@pZQT!yVcgLv;lb?^#QlgjfSr>i_o9cCm%Le5ZOsW-4JT^D}R4hv3FW|7Q$`4^s@q;mk+?3t>^FXX|e<cVtQ?>!HYy&)=15UU5FG0-Es32VKnO8G;r;Qs%B`cZ<i(g-T-al+Nu_g)Fx2<`6*2ubDk(-z(fm21c^$?&sq|A0YAQL@W9)`H9d8+=>$(r2vuKu<5ujIonC<=-XU)9lSX)^$j<YAF`h7pU8#DgZV8Unm{y4KmuTDl=E$=xhIT`Xx3mF`2sL8XV~m|FC2{YLXszwz{>f4GOq$C*B6oGn#bYR|&hyLIEp5UqOobw-Yb1(Vu<_f}2BR98Q;O~AW6j6^~aI|s$deYstoau=jGuRQG5&T`usRY$2BtA-w%>RffuahTf4M~2d%PQJR?kOF<KFwa1NYiEvl%B;oT(cq<{=50|gkEc_E&F6s^KnR#k4q);yW6x6fe0+9pr0fPn&mc;-DC}+j1t`MEgoMVPM+U9{5Ww$etStoa;xq+lL?A>>giY;)!F`!qoKi1j@;}quR);iiVvDB`{|BF30h#'))

def emit_failure(note, output=""):
    print(f"note={note}")
    for line in output.splitlines()[-12:]:
        print(f"note=oracle-output: {line}")
    print("FAIL(correctness)")

def main():
    repo = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/actix-web")
    if not (repo / "actix-web").is_dir():
        emit_failure(f"repository not found at {repo}")
        return
    with tempfile.TemporaryDirectory() as tmp:
        run = pathlib.Path(tmp)
        (run / "src").mkdir()
        (run / "src/main.rs").write_bytes(RUST)
        manifest = f"""[package]
name="actix-web-nodus-oracle"
version="0.1.0"
edition="2021"
[dependencies]
actix-web={{path="{repo / 'actix-web'}",default-features=false}}
[patch.crates-io]
actix-http={{path="{repo / 'actix-http'}"}}
actix-router={{path="{repo / 'actix-router'}"}}
actix-web-codegen={{path="{repo / 'actix-web-codegen'}"}}
"""
        (run / "Cargo.toml").write_text(manifest)
        try:
            result = subprocess.run(["cargo", "run", "--offline", "--quiet", "--manifest-path", str(run / "Cargo.toml")], text=True, capture_output=True, timeout=820)
        except subprocess.TimeoutExpired as error:
            emit_failure("oracle cargo run timed out", (error.stdout or "") + (error.stderr or ""))
            return
        output = result.stdout + result.stderr
        if result.returncode:
            emit_failure(f"oracle build/run failed with status {result.returncode}", output)
            return
        lines = output.splitlines()
        verdicts = [line for line in lines if line in VERDICTS]
        if len(verdicts) != 1:
            emit_failure(f"Rust probe emitted {len(verdicts)} canonical verdict lines", output)
            return
        for line in lines:
            if line.startswith(("metric=", "control=", "note=")):
                print(line)
        print(verdicts[0])

if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        emit_failure(f"oracle launcher error: {error}")
