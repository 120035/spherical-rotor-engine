import numpy as np
e=11.6e-3; R=80.9e-3
th=np.linspace(0,6*np.pi,108001)  # shaft angle, 3 revs = one chamber cycle
res={}
for k in range(3):
    ph=th/3+2*np.pi*k/3
    x=e*np.cos(th)+R*np.cos(ph); y=e*np.sin(th)+R*np.sin(ph)
    dx=-e*np.sin(th)-(R/3)*np.sin(ph); dy=e*np.cos(th)+(R/3)*np.cos(ph)
    ddx=-e*np.cos(th)-(R/9)*np.cos(ph); ddy=-e*np.sin(th)-(R/9)*np.sin(ph)
    # apex radial unit vector (from rotor centre) = (cos ph, sin ph)
    ux=np.cos(ph); uy=np.sin(ph)
    # housing normal = rotate tangent by 90deg; tangent (dx,dy), normal (dy,-dx)
    n=np.hypot(dx,dy); nx=dy/n; ny=-dx/n
    # trochoid outward normal: check with analytic. For 2-lobe peritrochoid, compare with rotor-radial: dot>0
    dot=nx*ux+ny*uy
    nx=np.where(dot<0,-nx,nx); ny=np.where(dot<0,-ny,ny)
    # rotor centre
    # second derivative wrt shaft angle -> accel = Om^2 * d2P/dth2
    ar = ddx*ux+ddy*uy          # accel component along apex radial (rotor)
    an = ddx*nx+ddy*ny          # accel component along housing normal
    # sliding speed
    v = np.hypot(dx,dy)
    # radial sliding velocity of apex relative to rotor: d/dth of |P-C| = R constant -> 0
    # tangential (cut) component of accel in slot
    res[k]=(ar,an,np.degrees(np.arccos(np.clip(ux*nx+uy*ny,-1,1))),v)
np.savez('kin.npz',th=th,**{f"{k}":np.array(res[k]) for k in res})
for rpm in [6000]:
    Om=rpm*2*np.pi/60
    for k in range(3):
        ar,an,tilt,v=res[k]
        # outward inertial force on seal = -m*a_along_outward
        print(rpm,k,"a_rotorradial*Om2 (m/s2) min %.0f max %.0f"%(ar.min()*Om**2,ar.max()*Om**2),
              " a_housenormal min %.0f max %.0f"%(an.min()*Om**2,an.max()*Om**2),"tilt max %.1f"%tilt.max())
