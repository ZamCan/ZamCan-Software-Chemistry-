import math
def burette_delivery(initial_ml, final_ml, capacity_ml):
    if not all(math.isfinite(x) for x in (initial_ml, final_ml, capacity_ml)):
        raise ValueError('finite readings required')
    if not 0 <= initial_ml <= final_ml <= capacity_ml or capacity_ml <= 0:
        raise ValueError('readings must be ordered within positive capacity; no refill assumed')
    return final_ml - initial_ml
def pendulum_period(length_m, gravity_m_s2, amplitude_deg):
    if not all(math.isfinite(x) for x in (length_m, gravity_m_s2, amplitude_deg)):
        raise ValueError('finite inputs required')
    if length_m <= 0 or gravity_m_s2 <= 0 or not 0 <= amplitude_deg <= 10:
        raise ValueError('positive length/gravity and amplitude 0–10 degrees required')
    return 2 * math.pi * math.sqrt(length_m / gravity_m_s2)
