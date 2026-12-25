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


