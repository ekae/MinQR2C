import math
from shapely import *
import numpy as np
from graph_tools import *

def find_fermat_point(p1, p2, p3):
    def round_point(point,decimal_digit = 9):
    
        # print(point)
        return Point(round(point.x, decimal_digit), round(point.y, decimal_digit))
    
    def fermat_intersection(lines):

        # Find intersections
        intersection1 = lines[0].intersection(lines[1])
        intersection2 = lines[0].intersection(lines[2])
        intersection3 = lines[1].intersection(lines[2])
        if intersection1.is_empty or intersection2.is_empty or intersection3.is_empty:
            # print("no fermat point1")
            return None
        else:
            intersection1 = round_point(intersection1)
            intersection2 = round_point(intersection2)
            intersection3 = round_point(intersection3)

        if intersection_all([intersection1, intersection2, intersection3]):
            return intersection1
        else:
            # print("no fermat point2")
            return None
        
    two_clockwise_test = [1, -1]
    
    for cw_direction in two_clockwise_test:
         
        p4 = find_equilateral_triangle_vertex(p1, p2, cw_direction)
        p5 = find_equilateral_triangle_vertex(p2, p3, cw_direction)
        p6 = find_equilateral_triangle_vertex(p3, p1, cw_direction)

        #create Fermat line
        p3p4 = LineString([p3, p4])
        p1p5 = LineString([p1, p5])
        p2p6 = LineString([p2, p6])

        fermat_lines = [p3p4, p1p5, p2p6]

        fermat_point = fermat_intersection(fermat_lines)
        
        if fermat_point != None:
            return fermat_point
    
    return None


def find_equilateral_triangle_vertex(a, b, cw=1):
    """
    Find the third vertex of an equilateral triangle given two vertices.
    
    :param a: First vertex
    :param b: Second vertex
    :param cw: Clockwise direction (1 for clockwise, -1 for counterclockwise)
    :return: Third vertex as Point object
    """
    base_vector = LineString([a, b])
    rotated_vector = affinity.rotate(base_vector, 60 * cw, origin=(a.x, a.y))
    return Point(rotated_vector.coords[1])


def calc_distance(p1, p2):
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

def calculate_angle(p1, p2, p3):
    """
    Calculate the angle at p2 formed by three points p1, p2, and p3.
    
    :param p1: Tuple (x1, y1) - First point
    :param p2: Tuple (x2, y2) - Second point (vertex of the angle)
    :param p3: Tuple (x3, y3) - Third point
    :return: Angle at p2 in degrees
    """
    # Create vectors
    v1 = (p1[0] - p2[0], p1[1] - p2[1])
    v2 = (p3[0] - p2[0], p3[1] - p2[1])
    
    # Calculate dot product and magnitudes
    dot_product = v1[0] * v2[0] + v1[1] * v2[1]
    mag_v1 = math.sqrt(v1[0]**2 + v1[1]**2)
    mag_v2 = math.sqrt(v2[0]**2 + v2[1]**2)
    
    # Calculate cosine of the angle
    if mag_v1 == 0 or mag_v2 == 0:
        raise ValueError("Magnitude of one of the vectors is zero; points must not overlap.")
    cos_theta = dot_product / (mag_v1 * mag_v2)
    
    # Numerical stability: Clamp cosine value to [-1, 1]
    cos_theta = max(-1.0, min(1.0, cos_theta))
    
    # Calculate angle in radians and then convert to degrees
    angle_rad = math.acos(cos_theta)
    angle_deg = math.degrees(angle_rad)
    
    return angle_deg

def triangle_angles(A, B, C):
    """
    Calculate all angles of a triangle formed by points A, B, and C.
    
    :param A: Tuple (x1, y1) - First point
    :param B: Tuple (x2, y2) - Second point
    :param C: Tuple (x3, y3) - Third point
    :return: A tuple of three angles (in degrees) corresponding to A, B, and C.
    """
    angle_A = calculate_angle(B, A, C)
    angle_B = calculate_angle(A, B, C)
    angle_C = calculate_angle(A, C, B)
    return angle_A, angle_B, angle_C

def calc_steinernize_MST(Pa, Pb, Pc, R=1):
        
        # three_inputs = [(Pa.x, Pa.y), (Pb.x, Pb.y), (Pc.x, Pc.y)]
        edges = [(Pa, Pb), (Pb, Pc)]
        extra_discs = []
        
        for u, v in edges:
            
            x1, y1 = u.x, u.y
            x2, y2 = v.x, v.y
            dx, dy = (x2 - x1), (y2 - y1)

            # Prefer stored length; fall back to Euclidean if missing
            L = math.hypot(dx, dy)

            if L <= R:
                # Already within span; no extra discs needed
                continue

            # Number of interior points so that each gap <= lmax
            # This formula works uniformly for all L:
            # if lmax < L <= 2*lmax -> n = 1 (midpoint),
            # if 2*lmax < L <= 3*lmax -> n = 2, etc.
            n = math.ceil(L / R) - 1

            # Parametric positions along the segment at equal spacing
            step = 1.0 / (n + 1)
            for i in range(1, n + 1):
                t = i * step
                extra_discs.append((x1 + dx * t, y1 + dy * t))
                
        return extra_discs

def circle_circle_intersection_nearest(C1, C2, R1, R2, Pa):
    """
    Find the intersection point of two circles nearest to point Pa.
    
    :param C1: Center of first circle
    :param C2: Center of second circle
    :param R1: Radius of first circle
    :param R2: Radius of second circle
    :param Pa: Reference point
    :return: Nearest intersection point as Point object or None
    """
    C1 = np.array((C1.x, C1.y), dtype=float)
    C2 = np.array((C2.x, C2.y), dtype=float)
    Pa = np.array((Pa.x, Pa.y), dtype=float)

    # Distance between centers
    d = np.linalg.norm(C2 - C1)

    # No intersection: circles are separate or one contains the other
    if d > R1 + R2 or d < abs(R1 - R2) or d == 0:
        return None

    # Find point P2 which is the midpoint along the line between C1 and C2
    a = (R1**2 - R2**2 + d**2) / (2 * d)
    P2 = C1 + a * (C2 - C1) / d

    # Height from P2 to the intersection points
    h = np.sqrt(R1**2 - a**2)

    # Direction vector perpendicular to line C1C2
    perp = np.array([-(C2 - C1)[1], (C2 - C1)[0]]) / d

    # Two intersection points
    inter1 = P2 + h * perp
    inter2 = P2 - h * perp

    # Return the one closer to Pa
    if np.linalg.norm(inter1 - Pa) < np.linalg.norm(inter2 - Pa):
        return Point(inter1)
    else:
        return Point(inter2)
    
def calc_ijkF(Pa, Pb, Pc, Px, R):

    PaPb = euclidean_distance((Pa.x,Pa.y),(Pb.x,Pb.y))
    PaPc = euclidean_distance((Pa.x,Pa.y),(Pc.x,Pc.y))
    PbPc = euclidean_distance((Pb.x,Pb.y),(Pc.x,Pc.y))
    PaPx = euclidean_distance((Pa.x,Pa.y),(Px.x,Px.y))
    PbPx = euclidean_distance((Pb.x,Pb.y),(Px.x,Px.y))
    PcPx = euclidean_distance((Pc.x,Pc.y),(Px.x,Px.y))
    iX = math.ceil(PaPx/R)
    jX = math.ceil(PbPx/R)
    kX = math.ceil(PcPx/R)
    return iX, jX, kX

def normalize_points(pa, pb, pc, R=1.0):
    pb = np.array(pb, dtype=float)
    pc = np.array(pc, dtype=float)
    pa = np.array(pa, dtype=float)
    v = pc - pb
    d = np.linalg.norm(v)
    if d == 0:
        raise ValueError("pb and pc must be distinct")
    pa0 = pa - pb
    pc0 = pc - pb
    angle = -math.atan2(pc0[1], pc0[0])
    ca, sa = math.cos(angle), math.sin(angle)
    Rm = np.array([[ca, -sa],[sa, ca]])
    pa1 = Rm @ pa0
    pc1 = Rm @ pc0
    s = 1.0 / d
    pa2 = pa1 * s
    pb2 = np.array([0.0, 0.0])
    pc2 = pc1 * s
    return pa2, pb2, pc2, s*R


def three_exact_bounded_edge_eq6(Pa, Pb, Pc, PF, R, is_normalize = False):
    
    def integers_between(r1, r2):
        if r1 > r2:
            temp = r1
            r1 = r2
            r2 = temp

        low = math.ceil(r1)
        high = math.floor(r2)
        return list(range(low, high+1))

    def integers_between_minmax_list(r1, r2):
        low = min(math.ceil(r1), math.floor(r2))
        high = max(math.ceil(r1), math.floor(r2))
        return list(range(low, high+1))

    def quartic_below_zero_check(X, A, B, C, D, E):
        formula = A*(X**4) + B*(X**3) + C*(X**2) + D*X + E
        if formula <= 0:
            return True
        else:
            return False
    
    def calc_eq6_normalize(Pa, Pb, Pc, i, j, k, t, R):
    
        Pa, Pb, Pc, Rdat = normalize_points((Pa.x, Pa.y), (Pb.x, Pb.y), (Pc.x, Pc.y), R)
        Xa = Pa[0]
        Ya = Pa[1]

        a = (((j - k) * Rdat) + 1) / 2
        b = a - Xa
        s = a*(1 - a) * Rdat
        c0 = Rdat * (t + 2) - 1
        m = ((2*a) - 1) * Rdat
        A2 = (m**2) + (4*s*Rdat) - (4*(Rdat**2))
        A1 = (2*m*b) + (4*s) + (4*Rdat*c0)
        A0 = (b**2) + (Ya**2) - (c0**2)

        Q4 = A2**2
        Q3 = 2*A2*A1
        Q2 = (A1**2) + (2*A2*A0) - (16*(Ya**2)*s*Rdat)
        Q1 = (2*A1*A0) - (16*(Ya**2)*s)
        Q0 = A0**2

        coefficients = [Q4, Q3, Q2, Q1, Q0]

        # Find roots
        roots = np.roots(coefficients)
        roots_real = [r.real for r in roots if abs(r.imag) < 1e-10]

        # print("roots", roots)
        # print("roots_real", roots_real)
        # print("coefficients", coefficients)

        less_than_zero_interval = []
        candidate_delta_z = []
        substitute_diff = ((j+k)/2) + (1/(2*Rdat))
        for i_ter in range(len(roots_real)-1):
            mid = ((roots_real[i_ter] - roots_real[i_ter+1])/2) + roots_real[i_ter+1]
            if quartic_below_zero_check(mid,*coefficients):
                less_than_zero_interval.append((roots_real[i_ter]-substitute_diff,roots_real[i_ter+1]-substitute_diff))
                candidate_delta_z.extend(integers_between(roots_real[i_ter]-substitute_diff,roots_real[i_ter+1]-substitute_diff))

        # print("less_than_zero_interval",less_than_zero_interval)
        # print("candidate_delta_z",candidate_delta_z)

        Ci, Cj, Ck = None, None, None 
        # print(f"where i = {iF}+{jF}+{kF}-{j}-{k}-2 >> {iF+jF+kF-j-k-2}")
        # print(f"ijk setting {(i,j,k)} R={R}")
        for z in candidate_delta_z:
            Ci = i-(2*z)
            Cj = j+z
            Ck = k+z
            # print(f"Δz = {z} || CV = {(Ci, Cj, Ck)}")
            point_Pj = circle_circle_intersection_nearest(Point(Pb), Point(Pc), Cj*Rdat, Ck*Rdat, Point(Pa))
            if point_Pj:
                Pj_to_Pa = point_Pj.distance(Point(Pa))
                if Pj_to_Pa <= (Ci*Rdat):# and Ci >= 1 and Cj >= 1 and Ck >= 1:
                    # print(f"- ✅ {Pj_to_Pa} <= {Ci*Rdat}")
                    # print(f"- check {Ci+Cj+Ck}={t+t_diff}")
                    circle_circle_intersection_nearest(Point(Pb), Point(Pc), Cj*Rdat, Ck*Rdat, Point(Pa))
                    return Ci, Cj, Ck
                else:
                    # print(f"- ❌ {Pj_to_Pa} <= {Ci*Rdat}")
                    pass

        return None, None, None
    
    # print("checking...", Pa, Pb, Pc)
    iF, jF, kF = calc_ijkF(Pa, Pb, Pc, PF, R)
    t = iF + jF + kF - 2
    cTF = t
    optimal_Ia = PF#None #PF
    optimal_cost = cTF#np.inf #cTF
    
    # print("check PbPF and PcPF", jF, kF)
    if kF > jF:
        temp = kF
        kF = jF
        jF = temp
        temp = Pc
        Pc = Pb
        Pb = temp
        # print("adj PbPF and PcPF", jF, kF)
    
    no_intersec = True
    
    param_list = [(iF-2, jF, kF),
                  (iF-3, jF, kF+1),
                  (iF-4, jF, kF+2),
                  (iF-3, jF+1, kF),
                  (iF-1, jF, kF),
                  (iF-2, jF, kF+1),
                  (iF-3, jF, kF+2),
                  (iF-2, jF+1, kF)]
    
    for i, param in enumerate(param_list):
        
        if (i < 4):
            t_diff = 0
        else:
            t_diff = 1
        
        if (param_list[i][0]+param_list[i][1]+param_list[i][2]) == t+t_diff:
            
            # print(f"✅ {param_list[i][0]}+{param_list[i][1]}+{param_list[i][2]} == {t}+{t_diff} ~~ {param_list[i][0]+param_list[i][1]+param_list[i][2]} == {t+t_diff}")
            
            convex_i, convex_j, convex_k = calc_eq6_normalize(Pa, Pb, Pc, param_list[i][0], param_list[i][1], param_list[i][2], t, R)
            
            if convex_i or convex_j or convex_k:
                Pj = circle_circle_intersection_nearest(Pb, Pc, convex_j*R, convex_k*R, Pa)
                if Pj:
                    optimal_cost = t+t_diff-2
                    optimal_Ia = Pj
                    # print("Pj cost",optimal_cost)
                    return optimal_cost, optimal_Ia
        else:
            # print(f"❌ {param_list[i][0]}+{param_list[i][1]}+{param_list[i][2]} == {t}+{t_diff} ~~ {param_list[i][0]+param_list[i][1]+param_list[i][2]} == {t+t_diff}")
            pass
        
    # print("PF cost",optimal_cost)
    return optimal_cost, optimal_Ia



# def calculate_angle(p1, p2, p3):
#     # Calculate the lengths of the sides
#     a = p1.distance(p2)
#     b = p2.distance(p3)
#     c = p3.distance(p1)
#     # print("distance:",a,b,c)
    
#     # Calculate the angles using the law of cosines
#     angle_A = math.degrees(math.acos(clamp((b**2 + c**2 - a**2) / (2 * b * c))))
#     angle_B = math.degrees(math.acos(clamp((a**2 + c**2 - b**2) / (2 * a * c))))
#     angle_C = math.degrees(math.acos(clamp((a**2 + b**2 - c**2) / (2 * a * b))))
#     # angle_A = math.degrees(math.acos((b**2 + c**2 - a**2) / (2 * b * c)))
#     # angle_B = math.degrees(math.acos((a**2 + c**2 - b**2) / (2 * a * c)))
#     # angle_C = math.degrees(math.acos((a**2 + b**2 - c**2) / (2 * a * b)))
    
#     return angle_A, angle_B, angle_C

# def normalize_points(pa, pb, pc):
#     pb = np.array((pb.x,pb.y), dtype=float)
#     pc = np.array((pc.x,pc.y), dtype=float)
#     pa = np.array((pa.x,pa.y), dtype=float)
#     v = pc - pb
#     d = np.linalg.norm(v)
#     if d == 0:
#         raise ValueError("pb and pc must be distinct")
#     pa0 = pa - pb
#     pc0 = pc - pb
#     angle = -math.atan2(pc0[1], pc0[0])
#     ca, sa = math.cos(angle), math.sin(angle)
#     Rm = np.array([[ca, -sa],[sa, ca]])
#     pa1 = Rm @ pa0
#     pc1 = Rm @ pc0
#     s = 1.0 / d
#     pa2 = pa1 * s
#     pb2 = np.array([0.0, 0.0])
#     pc2 = pc1 * s
#     return pa2, pb2, pc2, s

# def three_exact_bounded_edge(Pa, Pb, Pc, PF, R):
    
#     def circle_circle_intersection_nearest(C1, C2, R1, R2, Pa):
#         C1 = np.array((C1.x,C1.y), dtype=float)
#         C2 = np.array((C2.x,C2.y), dtype=float)
#         Pa = np.array((Pa.x,Pa.y), dtype=float)

#         # Distance between centers
#         d = np.linalg.norm(C2 - C1)

#         # No intersection: the circles are separate or one is contained within the other
#         if d > R1 + R2 or d < abs(R1 - R2) or d == 0:
#             print("- no circle intersection")
#             return None

#         # Find point P2 which is the midpoint along the line between C1 and C2
#         a = (R1**2 - R2**2 + d**2) / (2 * d)
#         P2 = C1 + a * (C2 - C1) / d

#         # Height from P2 to the intersection points
#         h = np.sqrt(R1**2 - a**2)

#         # Direction vector perpendicular to line C1C2
#         perp = np.array([-(C2 - C1)[1], (C2 - C1)[0]]) / d

#         # Two intersection points
#         inter1 = P2 + h * perp
#         inter2 = P2 - h * perp

#         # Return the one closer to Pa
#         if np.linalg.norm(inter1 - Pa) < np.linalg.norm(inter2 - Pa):
#             return Point(inter1)
#         else:
#             return Point(inter2)
    
#     def calc_ijkF(Pa, Pb, Pc, Px):

#         PaPb = euclidean_distance((Pa.x,Pa.y),(Pb.x,Pb.y))
#         PaPc = euclidean_distance((Pa.x,Pa.y),(Pc.x,Pc.y))
#         PbPc = euclidean_distance((Pb.x,Pb.y),(Pc.x,Pc.y))
#         PaPx = euclidean_distance((Pa.x,Pa.y),(Px.x,Px.y))
#         PbPx = euclidean_distance((Pb.x,Pb.y),(Px.x,Px.y))
#         PcPx = euclidean_distance((Pc.x,Pc.y),(Px.x,Px.y))
#         iX = math.ceil(PaPx/R)
#         jX = math.ceil(PbPx/R)
#         kX = math.ceil(PcPx/R)
#         return iX, jX, kX
    
#     iF, jF, kF = calc_ijkF(Pa, Pb, Pc, PF)
#     t = iF + jF + kF - 2
#     cTF = t
#     optimal_Ia = PF#None #PF
#     optimal_cost = cTF#np.inf #cTF
    
#     # print("check PbPF and PcPF", jF, kF)
#     if kF > jF:
#         temp = kF
#         kF = jF
#         jF = temp
#         temp = Pc
#         Pc = Pb
#         Pb = temp
#     print(Pa, Pb, Pc, "t=",cTF)
    
#     no_intersec = True
    
#     param_list = [(iF-2, jF, kF),
#                   (iF-3, jF, kF+1),
#                   (iF-4, jF, kF+2),
#                   (iF-3, jF+1, kF),
#                   (iF-1, jF, kF),
#                   (iF-2, jF, kF+1),
#                   (iF-3, jF, kF+2),
#                   (iF-2, jF+1, kF)]
    
#     for i, param in enumerate(param_list):
        
#         if (i < 4):
#             t_diff = 0
#         else:
#             t_diff = 1
            
        
#         if (param_list[i][0]+param_list[i][1]+param_list[i][2]) == t+t_diff and param_list[i][0] >= 0 and param_list[i][1] >= 0 and param_list[i][2] >= 0:
#             print(f"✅ {param_list[i][0]}+{param_list[i][1]}+{param_list[i][2]} == {t}+{t_diff} ~~ {param_list[i][0]+param_list[i][1]+param_list[i][2]} == {t+t_diff}")
#             # print(f"Pa, Pb, Pc = {param_list[i][0]}, {param_list[i][1]}, {param_list[i][2]}")
#             Pj = circle_circle_intersection_nearest(Pb, Pc, param_list[i][1]*R, param_list[i][2]*R, Pa)
#             # print(f"Pj = {Pj}")
#             if Pj is not None:
#                 iJ, jJ, kJ = calc_ijkF(Pa, Pb, Pc, Pj)
#                 cTJ = iJ + jJ + kJ - 2
#                 # print(f"cost = {cTJ}")
#                 if cTJ < optimal_cost:
#                     print(f"update cost {optimal_cost} to {cTJ}")
#                     optimal_cost = cTJ
#                     optimal_Ia = Pj
#                     return optimal_cost, optimal_Ia
#         else:
#             print(f"❌ {param_list[i][0]}+{param_list[i][1]}+{param_list[i][2]} == {t}+{t_diff} ~~ {param_list[i][0]+param_list[i][1]+param_list[i][2]} == {t+t_diff}")
                
#     return optimal_cost, optimal_Ia