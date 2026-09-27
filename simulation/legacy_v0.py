from __future__ import annotations
import argparse, json, math, random, statistics
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class Config:
    center_lat: float = 39.479912
    center_lon: float = 8.571033
    radius_m: float = 1000.0
    scenarios: int = 10000
    sensor_count: int = 25
    placement: str = "hex"
    seed: int = 42
    detection_threshold: float = 0.35
    base_detection_radius_m: float = 100.0
    downwind_gain: float = 2.2
    crosswind_sigma_deg: float = 28.0
    response_tau_min: float = 4.0
    wind_speed_min_ms: float = 1.0
    wind_speed_max_ms: float = 9.0
    max_detection_min: float = 60.0

def load_config(path):
    cfg=Config()
    if path:
        data=json.loads(Path(path).read_text())
        for k,v in data.items():
            if hasattr(cfg,k):
                setattr(cfg,k,v)
    return cfg

def point_in_circle(rng,radius):
    a=rng.random()*2*math.pi
    r=radius*math.sqrt(rng.random())
    return r*math.cos(a), r*math.sin(a)

def hex_points(radius,n):
    if n<=1:
        return [(0.0,0.0)]
    area=math.pi*radius*radius
    spacing=math.sqrt((2*area)/(math.sqrt(3)*n))
    pts=[]
    ystep=spacing*math.sqrt(3)/2
    y=-radius
    row=0
    while y<=radius:
        x=-radius+(0.5*spacing if row%2 else 0.0)
        while x<=radius:
            if x*x+y*y<=radius*radius:
                pts.append((x,y))
            x+=spacing
        y+=ystep
        row+=1
    pts.sort(key=lambda p:p[0]*p[0]+p[1]*p[1])
    if len(pts)<n:
        missing=n-len(pts)
        for i in range(missing):
            a=2*math.pi*i/max(1,missing)
            pts.append((0.92*radius*math.cos(a),0.92*radius*math.sin(a)))
    return pts[:n]

def random_points(rng,radius,n):
    return [point_in_circle(rng,radius) for _ in range(n)]

def risk_based_points(rng,radius,n):
    pts=[]
    for _ in range(n):
        rmax=radius*(0.55 if rng.random()<0.6 else 1.0)
        pts.append(point_in_circle(rng,rmax))
    return pts

def place_sensors(cfg,rng):
    if cfg.placement=="hex":
        return hex_points(cfg.radius_m,cfg.sensor_count)
    if cfg.placement=="random":
        return random_points(rng,cfg.radius_m,cfg.sensor_count)
    if cfg.placement=="risk":
        return risk_based_points(rng,cfg.radius_m,cfg.sensor_count)
    raise ValueError("placement must be hex, random or risk")

def angle_diff(a,b):
    return (a-b+math.pi)%(2*math.pi)-math.pi

def sensor_signal(ix,iy,sx,sy,wind_dir,wind_speed,cfg):
    dx=sx-ix
    dy=sy-iy
    dist=math.hypot(dx,dy)
    if dist<1e-6:
        return 10.0,0.1
    bearing=math.atan2(dy,dx)
    diff=angle_diff(bearing,wind_dir)
    sigma=math.radians(cfg.crosswind_sigma_deg)
    directional=math.exp(-0.5*(diff/sigma)**2)
    reach=cfg.base_detection_radius_m*(1+cfg.downwind_gain*min(wind_speed/6.0,1.5))
    radial=math.exp(-dist/max(1.0,reach))
    signal=directional*radial+0.18*math.exp(-dist/max(1.0,cfg.base_detection_radius_m*0.7))
    travel_min=(dist/max(0.5,wind_speed))/60.0
    response=cfg.response_tau_min/max(signal,0.05)
    return signal, travel_min+response

def xy_to_latlon(x,y,cfg):
    lat=cfg.center_lat+y/111320.0
    lon=cfg.center_lon+x/(111320.0*math.cos(math.radians(cfg.center_lat)))
    return lat,lon

def run(cfg):
    rng=random.Random(cfg.seed)
    sensors=place_sensors(cfg,rng)
    detected=0
    times=[]
    within={5:0,10:0,20:0,30:0,60:0}
    for _ in range(cfg.scenarios):
        ix,iy=point_in_circle(rng,cfg.radius_m)
        wind_dir=rng.random()*2*math.pi
        wind_speed=rng.uniform(cfg.wind_speed_min_ms,cfg.wind_speed_max_ms)
        best=None
        for sx,sy in sensors:
            signal,t=sensor_signal(ix,iy,sx,sy,wind_dir,wind_speed,cfg)
            if signal>=cfg.detection_threshold and t<=cfg.max_detection_min:
                if best is None or t<best:
                    best=t
        if best is not None:
            detected+=1
            times.append(best)
            for threshold in within:
                if best<=threshold:
                    within[threshold]+=1
    pct=lambda x:100*x/cfg.scenarios
    p90=None
    if times:
        st=sorted(times)
        p90=st[max(0,min(len(st)-1,math.ceil(.9*len(st))-1))]
    return {
        "config":asdict(cfg),
        "sensor_count":len(sensors),
        "detected_pct":pct(detected),
        "within_5_min_pct":pct(within[5]),
        "within_10_min_pct":pct(within[10]),
        "within_20_min_pct":pct(within[20]),
        "within_30_min_pct":pct(within[30]),
        "within_60_min_pct":pct(within[60]),
        "median_detection_min":statistics.median(times) if times else None,
        "p90_detection_min":p90,
        "sensors_xy_m":[
            {
                "x":round(x,2),
                "y":round(y,2),
                "lat":round(xy_to_latlon(x,y,cfg)[0],6),
                "lon":round(xy_to_latlon(x,y,cfg)[1],6)
            }
            for x,y in sensors
        ]
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--placement",choices=["hex","random","risk"])
    ap.add_argument("--sensors",type=int)
    ap.add_argument("--scenarios",type=int)
    ap.add_argument("--output")
    args=ap.parse_args()
    cfg=load_config(args.config)
    if args.placement:
        cfg.placement=args.placement
    if args.sensors:
        cfg.sensor_count=args.sensors
    if args.scenarios:
        cfg.scenarios=args.scenarios
    result=run(cfg)
    text=json.dumps(result,indent=2)
    if args.output:
        Path(args.output).write_text(text)
    print(text)

if __name__=="__main__":
    main()
