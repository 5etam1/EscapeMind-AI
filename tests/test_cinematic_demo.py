"""Run from the project root. Exercise Cinematic V2 without starting a Live worker."""
import sys, runpy
from unittest.mock import patch
sys.path[:0]=['frontend','src']
import live_room,terminal,room_session as rs
with patch.object(live_room, 'preload'), patch.object(terminal, 'render'):
    app=runpy.run_path('frontend/app.py')
for errors in ([1,0,0,2,0,0,0,3,0],[0]*9):
    g=rs.new_game('RAG','Demo')
    for i,n in enumerate(errors):
        p=rs.load_room(g).puzzles[i%3]
        if 3<=i<6:
            rs.get_board(g)['found']=list(range(4))
            good=p.correct_order
            bad=good[::-1]
        else:
            good=p.correct_index
            bad=(good+1)%len(p.options)
        for j,v in enumerate([bad]*n+[good]):
            rs.answer(g,(i,j),v)
        rs.advance(g)
    d=app['play'](g)
    assert d['page']=='victory' and d['keys']==3 and d['solved']==9
    assert d['mistakes']==sum(errors) and d['hints']==(5 if any(errors) else 0)
    assert [r['score'] for r in d['rooms']]==([27,24,21] if any(errors) else [30]*3)
    assert d['percentage']==(80 if any(errors) else 100)
    assert 'puzzle_generator' not in sys.modules
    assert len(d['links']) == (3 if any(errors) else 0)
    assert bool(d['lecture']) == any(errors)
    assert sum(r['score'] for r in d['rooms']) == d['score']
    print('Demo passed:', d['score'], d['percentage'])
