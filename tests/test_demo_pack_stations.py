"""Duplicate authored station names must not erase earlier route functions."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import demo_pack

class DemoPackStations(unittest.TestCase):
    def test_duplicate_station_fails_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/"world.mcfunction").write_text("say demo\n")
            (root/"route.csv").write_text(
                "station,x,y,z,yaw,pitch,time,rain,action\n"
                "station-a,1,2,3,0,0,0,false,none\n"
                "station-a,4,5,6,0,0,0,false,none\n")
            output=root/"demo.zip"
            with patch.object(demo_pack,"DEMO",root):
                with self.assertRaisesRegex(ValueError,"Duplicate station"):
                    demo_pack.pack(output)
            self.assertFalse(output.exists())
