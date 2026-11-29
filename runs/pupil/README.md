# The trained network (the pupil): practice flights and the saved network

Each `practice_*.csv` is a pupil flying the 48 practice sessions alone (seed 2028's first 48 training-hour sessions,
753 arrivals; never learnt from), one row a session, scored as the planner alone is. The story is in the
[project plan](../../docs/project-plan.md#the-first-trained-network-29-november); the code is
[`approach/ai/pupil.py`](../../approach/ai/pupil.py).

| File | Pupil | Landed | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| `practice_01_first_copy.csv` | First copy: 100 teacher hours | 747 | 248 | 242 | 20.22 |
| `practice_02_order_cues.csv` | With the order cues | 741 | 256 | 119 | 19.51 |
| `practice_03_disturbed_teacher_hours.csv` | With 100 disturbed teacher hours as well | 751 | 168 | 103 | 18.96 |
| `practice_04_pupil_aboard_stack_cues.csv` | With 60 more, the pupil aboard, and the stack cues | 752 | 102 | 76 | 18.26 |
| `practice_05_spacing_cues.csv` | With 60 more again, and the spacing cues | 753 | 113 | 59 | 17.94 |
| `practice_06_one_at_a_time.csv` | The same 320 hours, speaking to one aircraft at a time, with the stack levels as given out | 747 | 82 | 73 | 17.99 |
| `practice_06_one_at_a_time_steady2.csv` | The same pupil, leaving a standing instruction alone until the new one is twice as likely | 751 | 59 | 48 | 17.86 |
| `practice_06_one_at_a_time_steady3.csv` | Three times as likely | 751 | 60 | 44 | 17.72 |
| `practice_06_one_at_a_time_steady5.csv` | Five times as likely | 738 | 184 | 63 | 18.82 |

The planner alone (the teacher) on the same sessions: 753 landed, 29 losses of separation, 14 go-arounds, 17.25
minutes per arrival.

`pupil_06_one_at_a_time.pt` is the network of the last four rows (17 cues; 436,849 weights). To fly it:

    PYTHONPATH=. python -m approach.ai.pupil fly --model runs/pupil/pupil_06_one_at_a_time.pt --sessions 48 --out runs/pupil/again

What it learnt from (not kept here: about 60 MB of recordings, made again by the commands in the module's notes):
100 hours of the teacher alone (seed 3001), 100 disturbed (seed 6001, noise 0.05), 60 disturbed with a pupil aboard
(seed 6002, noise 0.08) and 60 more (seed 6003), all from training hours.

Real traffic: [adsb.lol](https://www.adsb.lol), ODbL 1.0.
