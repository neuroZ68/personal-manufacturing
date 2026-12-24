import math
th = math.radians(70); c, s_ = math.cos(th), math.sin(th)
L = 250.0; m = 0.480; g = 9.81; W = m*g
xcm = L/2*c
print("W = %.3f N, tablet CoM %.1f mm behind lower edge, top edge %.1f mm behind, %.1f mm up" % (W, xcm, L*c, L*s_))
def Ftip(b, s, Ws=0.0, xs=None):
    if xs is None: xs = b/2
    return (W*(b-xcm) + Ws*(b-xs))/(s - b*c)
def reach(F, s, Ws=0.0):
    # stand weight at mid-depth of the reach
    return (F*s + W*xcm)/(W + Ws/2 + F*c)
for b in (80, 90):
    for s in (230, 250):
        print("reach %3d mm, tap at %d mm: tips at %.2f N (tablet only); with 100 g stand %.2f N" % (b, s, Ftip(b,s), Ftip(b,s,0.981)))
print()
print("tap N | reach, tap 20 mm below top | reach, tap at very top | with 100 g stand (tap 230)")
for F in (1,1.5,2,3,4,5):
    print("%4.1f | %6.1f | %6.1f | %6.1f" % (F, reach(F,230), reach(F,250), reach(F,230,0.981)))
print()
# sliding
for mu in (0.2,0.3,0.4,0.6,0.8,1.0):
    Wt = W + 0.08*g
    print("mu %.1f: slides at %.2f N" % (mu, mu*Wt/(s_ - mu*c)))
print()
# angle effect at 90 mm reach
for deg in (60,65,70,75,80):
    t = math.radians(deg); x = L/2*math.cos(t)
    print("angle %d: tip force at reach 90 = %.2f N" % (deg, W*(90-x)/(230-90*math.cos(t))))
# landscape guess 175 tall
for Lh in (175,):
    x = Lh/2*c
    print("landscape %d tall: tip at reach 90, tap 20 below top: %.2f N" % (Lh, W*(90-x)/((Lh-20)-90*c)))
# ballast for 3 N at reach 90, ballast at 80 mm ahead of rear edge
need = 3*(230-90*c) - W*(90-xcm)
print("ballast moment needed %.0f N mm -> %.0f g at 80 mm ahead of the rear edge" % (need, need/80/g*1000))
# gain per 10 mm
for b in (90,100,110,120,130,140,150,160,170,180):
    print(b, "%.2f" % Ftip(b,230), "%.2f"%Ftip(b,230,0.981))
