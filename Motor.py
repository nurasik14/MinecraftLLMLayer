import time
import asyncio

async def motor_loop(control, period=0.04, on_down=None, on_up=None):
    try:
        nowActiveKeys = set()
        prevActiveKeys = set()
        prevTickPeriod = period
        while True:
            startTick = time.monotonic()

            for key, item in control.timers.items():
                if control.timers[key] is not None:
                    control.timers[key] -= prevTickPeriod
                
                    if control.timers[key] <= 0:
                        control.timers[key] = None

            nowActiveKeys = {key for key, item in control.timers.items() if item is not None}
            downKeys = nowActiveKeys - prevActiveKeys
            upKeys = prevActiveKeys - nowActiveKeys
            
            if downKeys != set():
                if on_down is not None:
                    for k in downKeys:
                        on_down(k)
                print(f"{downKeys} DOWN {time.strftime('%X')}")
            if upKeys != set():
                if on_up is not None:
                    for k in upKeys:
                        on_up(k)  
                print(f"{upKeys} UP {time.strftime('%X')}")

            await asyncio.sleep(period)
            prevTickPeriod = time.monotonic() - startTick
            prevActiveKeys = nowActiveKeys
    finally:
        if nowActiveKeys != set(): 
            if on_up is not None:
                for k in nowActiveKeys:
                    on_up(k)
            print(f"{nowActiveKeys} UP {time.strftime('%X')}")

