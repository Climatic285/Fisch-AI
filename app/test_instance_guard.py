import unittest
from instance_guard import WindowsInstance
class Shared:
    def __init__(self):self.have_mutex=False;self.activated=False;self.closed=[]
    def create_event(self,n):return 'event'
    def create_mutex(self,n):previous=self.have_mutex;self.have_mutex=True;return 'mutex',previous
    def signal(self,h):self.activated=True;return True
    def pending(self,h):v=self.activated;self.activated=False;return v
    def close(self,h):self.closed.append(h)

class TestInstanceGuard(unittest.TestCase):
    def test_second_launch_signals_first_without_duplicate(self):
        a=Shared();first=WindowsInstance(a);second=WindowsInstance(a)
        self.assertTrue(first.primary);self.assertFalse(second.primary)
        self.assertTrue(first.poll());self.assertFalse(first.poll())
        self.assertIsNone(second.event);first.close();self.assertIsNone(first.mutex)
    def test_invalid_signal_fails_closed(self):
        a=Shared();first=WindowsInstance(a)
        a.signal=lambda h:False
        with self.assertRaises(OSError):WindowsInstance(a)
        first.close()
if __name__=='__main__':unittest.main()
