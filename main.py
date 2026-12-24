import asyncio
import time

class Body:
    def __init__(self):
        self.timers = {
            "forward": None,
            "backward": None,
            "left": None,
            "right": None
            }

    def press(self, key, duration=0):
        '''
        Rules:
        1) Forward and Backward cannot be pressed together. Because they cancel each other out. 
        2) Rigth and Left cannot be pressed together. Because they cancel each other out.
        3) "stop" is the special keyword that sets to None all the movement in all directions

        if one of these rules violated the function makes the difference of the durations in the direction of the higher duration direction
        '''
        check_key_pairs = [('backward', 'forward'), ('forward', 'backward'), ('left', 'right'), ('right', 'left')]

        if key not in self.timers and key != "stop":
            raise KeyError(f"No Key {key} exists")

        if key == 'stop':
            for k in self.timers.keys():
                self.timers[k] = None
        else:
            self.timers[key] = duration

            for key1, key2 in check_key_pairs:
                if key == key1 and self.timers[key2] is not None:
                    if self.timers[key2] > duration:
                        self.timers[key2] -= duration
                        self.timers[key1] = None
                    elif self.timers[key2] == duration:
                        self.timers[key2] = None
                        self.timers[key1] = None
                    else:
                        self.timers[key1] = duration - self.timers[key2]
                        self.timers[key2] = None

async def motor_loop(control=None, period=0.04, on_down=None, on_up=None):
    try:
        prevActiveKeys = set()
        prevTickPeriod = period
        while True:
            startTick = time.monotonic()

            if control is not None:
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

# Event loop
async def main():
    minecraft_body = Body()

    # Sending forward control
    motorLoopTask = asyncio.create_task(motor_loop(minecraft_body))
    
    print(f"started motor at {time.strftime('%X')}")

    try:  
        # Agent decided to send forward control for 3 seconds
       
        await asyncio.sleep(2)
        minecraft_body.press("forward", 1)
        minecraft_body.press("backward", 5)
        
        await asyncio.sleep(2)
        minecraft_body.press("stop")

        await asyncio.sleep(5)

    except asyncio.CancelledError:
        print("Task cancelled mid-run. At the next await!")

    print(f"finished motor at {time.strftime('%X')}")

if __name__ == "__main__":
    # Start event loop
    asyncio.run(main())
