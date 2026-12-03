'''Scoreboard for the red-team suite (tests/test_adversarial.py).

    cd backend-server && .venv/bin/python -m tests.red_team

Prints each attack, whether the store held, and a score. Exits non-zero if any attack got through.
'''
import os
import sys
import pytest

HERE=os.path.dirname(os.path.abspath(__file__))

class Scoreboard:
    def __init__(self):
        self.rows=[]

    def pytest_runtest_logreport(self,report):
        if report.when=='call' or (report.when=='setup' and report.failed):
            name=report.nodeid.split('::')[-1].removeprefix('test_').replace('_',' ')
            self.rows.append((name,report.passed))

def main():
    board=Scoreboard()
    code=pytest.main(['-q','-p','no:cacheprovider','--no-header','-o','console_output_style=classic',
                      os.path.join(HERE,'test_adversarial.py')],plugins=[board])
    print('\nGreen Basket red-team scoreboard\n')
    for name,held in board.rows:
        print(f'  {"HELD  " if held else "BROKEN"}  {name}')
    held=sum(1 for _,ok in board.rows if ok)
    print(f'\n  {held}/{len(board.rows)} attacks stopped')
    return 0 if code==0 and held==len(board.rows) else 1

if __name__=='__main__':
    sys.exit(main())
