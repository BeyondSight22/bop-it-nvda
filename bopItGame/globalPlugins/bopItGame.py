# Bop It Game for NVDA.
import os
import random

import config
import globalPluginHandler
import nvwave
import ui
import wx

SOUNDS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sounds")
COMMANDS = [
    ("Bop it", "space", "bop"),
    ("Twist it", "t", "twist"),
    ("Pull it", "p", "pull"),
    ("Spin it", "s", "spin"),
    ("Flick it", "f", "flick"),
]

config.conf.spec["bopItGame"] = {"highScore": "integer(default=0)"}


def _play(name):
    path = os.path.join(SOUNDS, name + ".wav")
    if os.path.exists(path):
        nvwave.playWaveFile(path, asynchronous=True)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    __gestures = {"kb:NVDA+alt+g": "toggle"}

    def __init__(self):
        super().__init__()
        self.playing = False
        self.score = 0
        self.current = None
        self._timer = None
        self._round = 0

    def terminate(self):
        self._stop_timer()
        super().terminate()

    def _stop_timer(self):
        if self._timer:
            self._timer.Stop()
            self._timer = None

    def _bind_keys(self):
        for _name, key, _sound in COMMANDS:
            self.bindGesture("kb:" + key, "answer_" + key)
        self.bindGesture("kb:escape", "stop")

    def _unbind_keys(self):
        for _name, key, _sound in COMMANDS:
            try:
                self.removeGestureBinding("kb:" + key)
            except Exception:
                pass
        try:
            self.removeGestureBinding("kb:escape")
        except Exception:
            pass

    def script_toggle(self, gesture):
        if self.playing:
            self._end("Game stopped")
        else:
            self.playing = True
            self.score = 0
            self._bind_keys()
            _play("start")
            ui.message("Bop It. Space bop, T twist, P pull, S spin, F flick.")
            wx.CallLater(1200, self._next)
    script_toggle.__doc__ = "Start or stop Bop It game"

    def _next(self):
        if not self.playing:
            return
        self._round += 1
        round_id = self._round
        self.current = random.choice(COMMANDS)
        _play(self.current[2])
        ui.message(self.current[0])
        limit = max(900, 3000 - self.score * 90)
        self._timer = wx.CallLater(limit, self._timeout, round_id)

    def _timeout(self, round_id):
        if self.playing and round_id == self._round:
            self._end("Too slow")

    def _answer(self, key):
        if not self.playing or not self.current:
            return
        self._stop_timer()
        if key == self.current[1]:
            self.score += 1
            _play("good")
            if self.score % 10 == 0:
                ui.message("Score %d" % self.score)
            wx.CallLater(450, self._next)
        else:
            self._end("Wrong. That was %s" % self.current[0])

    def script_answer_space(self, gesture):
        self._answer("space")

    def script_answer_t(self, gesture):
        self._answer("t")

    def script_answer_p(self, gesture):
        self._answer("p")

    def script_answer_s(self, gesture):
        self._answer("s")

    def script_answer_f(self, gesture):
        self._answer("f")

    def script_stop(self, gesture):
        self._end("Game stopped")

    def _end(self, reason):
        self._stop_timer()
        self.playing = False
        self.current = None
        self._unbind_keys()
        high = config.conf["bopItGame"]["highScore"]
        if self.score > high:
            high = self.score
            config.conf["bopItGame"]["highScore"] = high
            _play("good")
            ui.message("%s. Score %d. New high score." % (reason, self.score))
        else:
            _play("bad")
            ui.message("%s. Score %d. High score %d." % (reason, self.score, high))
