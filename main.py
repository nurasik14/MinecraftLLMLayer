import asyncio
import time

from BodyControls import Body
from Motor import motor_loop

# Current code problems
#TODO: 
# 1) Brain can perform action, but does not see what it is doing (Perseption loop)
# 2) Motor has to have reflexes to stop the damage, so Perseption loop has to deliver its output to both brain and motor


# Data structure to hold FIFO of came commands
# Or Idk other architecture to decide the priority of commands
# Urgency?


# Main brain loop
async def main():
    # Establishing the Body to control
    minecraftBody = Body()

    # Starting the 25Hz motor loop
    motorLoopTask = asyncio.create_task(motor_loop(minecraftBody))
    
    print(f"started motor at {time.strftime('%X')}")

    try:
        # Loading Brain with commands pre-start
        
        await asyncio.sleep(2)
        minecraftBody.press("forward", 1)
        minecraftBody.press("backward", 5)
            
        await asyncio.sleep(2)
        minecraftBody.press("stop")

        await asyncio.sleep(5)

        # Brain processing loop (reaction). Sends commands each iteration
        while True:
            
            break
            
            # Brain-control look has a period of 11 seconds 
            await asyncio.sleep(11)

    except asyncio.CancelledError:
        print("Task cancelled mid-run. At the next await!")

    # Motor task ends with the Brain.
    print(f"finished motor at {time.strftime('%X')}")

if __name__ == "__main__":
    asyncio.run(main())
