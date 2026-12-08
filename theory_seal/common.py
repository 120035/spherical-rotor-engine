import math
P_ATM=101325.0
DP=0.5e6
P1=P_ATM+DP
B_AX=61.7e-3        # rotor width
APEX_LEN=60.4e-3    # apex seal axial length
R_GAS=287.05
T0=293.15
MU_AIR={20:1.81e-5,40:1.90e-5,100:2.18e-5}

def comp_factor(p1=P1,p2=P_ATM):
    return (p1+p2)/(2*p2)

def slit_Q_std(h,w,L,n=1,mu=1.81e-5,dp=DP,comp=True):
    """isothermal compressible laminar slit; volume reported at downstream (std-approx), m3/s"""
    q=n*w*h**3*dp/(12*mu*L)
    return q*(comp_factor() if comp else 1.0)

def slit_h_for_Q(Qlpm,w,L,n=1,mu=1.81e-5,comp=True):
    q=Qlpm/60000
    f=comp_factor() if comp else 1.0
    return (q*12*mu*L/(n*w*DP*f))**(1/3)

def cyl_Leq(h0,Rred):
    """equivalent parallel-slit length for gap h(x)=h0+x^2/(2R): (3pi/8)*sqrt(2 R h0)"""
    return (3*math.pi/8)*math.sqrt(2*Rred*h0)

def orifice_Q_std_per_m2(p1=P1,p2=P_ATM,T=T0,Cd=1.0):
    g=1.4
    pr=p2/p1; prc=(2/(g+1))**(g/(g-1))
    if pr<prc:
        md=p1/math.sqrt(R_GAS*T)*math.sqrt(g)*(2/(g+1))**((g+1)/(2*(g-1)))
    else:
        md=p1/math.sqrt(R_GAS*T)*math.sqrt(2*g/(g-1)*(pr**(2/g)-pr**((g+1)/g)))
    rho_std=P_ATM/(R_GAS*T)
    return Cd*md/rho_std
