import numpy as np
P2=0.101325e6   # downstream atmospheric (abs)
DP=0.5e6        # static test gauge
P1=P2+DP
MU_AIR20=1.80e-5
b=61.7e-3       # rotor width = apex axial seal line (approx)
L_LAND=1.5e-3   # apex contact land along sliding direction (assumption, as previous)

def comp_factor(p1=P1,p2=P2):
    # isothermal compressible slit: mass flow ~ (p1^2-p2^2); volume at p2 per volume at p1-equivalent
    return (p1**2-p2**2)/(2*p2*(p1-p2))   # = (p1+p2)/(2 p2)

def Q_slit(h, L, w=b, n=1, mu=MU_AIR20, comp=True):
    # laminar, returns std-approx volume at downstream (m3/s)
    q = n*w*h**3*DP/(12*mu*L)
    return q*(comp_factor() if comp else 1.0)

def h_for_Q(Qlpm, L, w=b, n=1, mu=MU_AIR20, comp=True):
    q=Qlpm/60000
    f = comp_factor() if comp else 1.0
    return (q*12*mu*L/(n*w*DP*f))**(1/3)

def reynolds(h, L, mu=MU_AIR20, rho=None):
    # mean velocity in slit from incompressible estimate
    um = h**2*DP/(12*mu*L)
    rho = rho if rho else P1/(287.05*293.15)  # upstream density ~7.1
    return rho*um*2*h/mu, um

def knudsen(h, T=293.15, p=None):
    # mean free path air
    p = p if p else (P1+P2)/2
    mfp = 6.7e-8*(T/296.15)*(101325/p)  # ~67 nm at 1 atm (approx)
    return mfp/h

if __name__=="__main__":
    print("compressibility factor", comp_factor())
    for n,name in [(2,"2 apex/chamber"),(3,"3 apex")]:
        for comp in [False,True]:
            h54=h_for_Q(54,L_LAND,n=n,comp=comp); h18=h_for_Q(18,L_LAND,n=n,comp=comp)
            print(name, "comp" if comp else "incompr", "h54 um", h54*1e6, "h18 um", h18*1e6)
    for h in [2e-6,5e-6,10e-6,15e-6,20e-6,50e-6]:
        Re,um=reynolds(h,L_LAND)
        print("h um",h*1e6,"Re",Re,"u m/s",um,"Kn",knudsen(h))
