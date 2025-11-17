# Project README

## Project Description

Add your project description here.


## Project Structure

```
jarvis_production/
├── backend/
│   ├── app/
│   │   ├── __pycache__/
│   │   │   ├── jarvis_brain.cpython-312.pyc
│   │   │   ├── jarvis_brain.cpython-313.pyc
│   │   │   ├── main.cpython-312.pyc
│   │   │   ├── main.cpython-313.pyc
│   │   │   ├── state_manager.cpython-312.pyc
│   │   │   └── state_manager.cpython-313.pyc
│   │   ├── api/
│   │   │   ├── __pycache__/
│   │   │   │   ├── router.cpython-312.pyc
│   │   │   │   └── router.cpython-313.pyc
│   │   │   ├── endpoints/
│   │   │   │   ├── __pycache__/
│   │   │   │   │   ├── chat.cpython-312.pyc
│   │   │   │   │   ├── chat.cpython-313.pyc
│   │   │   │   │   ├── system.cpython-312.pyc
│   │   │   │   │   └── system.cpython-313.pyc
│   │   │   │   ├── chat.py
│   │   │   │   └── system.py
│   │   │   └── router.py
│   │   ├── core/
│   │   │   ├── __pycache__/
│   │   │   │   ├── config.cpython-312.pyc
│   │   │   │   └── config.cpython-313.pyc
│   │   │   └── config.py
│   │   ├── schemas/
│   │   │   ├── __pycache__/
│   │   │   │   ├── chat.cpython-312.pyc
│   │   │   │   └── chat.cpython-313.pyc
│   │   │   └── chat.py
│   │   ├── services/
│   │   │   ├── __pycache__/
│   │   │   │   ├── data_tools.cpython-312.pyc
│   │   │   │   ├── data_tools.cpython-313.pyc
│   │   │   │   ├── file_tools.cpython-312.pyc
│   │   │   │   ├── file_tools.cpython-313.pyc
│   │   │   │   ├── google_tools.cpython-312.pyc
│   │   │   │   ├── google_tools.cpython-313.pyc
│   │   │   │   ├── maps_navigation.cpython-312.pyc
│   │   │   │   ├── maps_navigation.cpython-313.pyc
│   │   │   │   ├── tool_manager.cpython-312.pyc
│   │   │   │   ├── tool_manager.cpython-313.pyc
│   │   │   │   ├── web_tools.cpython-312.pyc
│   │   │   │   └── web_tools.cpython-313.pyc
│   │   │   ├── data_tools.py
│   │   │   ├── file_tools.py
│   │   │   ├── google_tools.py
│   │   │   ├── maps_navigation.py
│   │   │   ├── tool_manager.py
│   │   │   └── web_tools.py
│   │   ├── jarvis_brain.py
│   │   ├── main.py
│   │   └── state_manager.py
│   ├── vosk-model-small-en-us-0.15/
│   │   ├── am/
│   │   │   └── final.mdl
│   │   ├── conf/
│   │   │   ├── mfcc.conf
│   │   │   └── model.conf
│   │   ├── graph/
│   │   │   ├── phones/
│   │   │   │   └── word_boundary.int
│   │   │   ├── disambig_tid.int
│   │   │   ├── Gr.fst
│   │   │   └── HCLr.fst
│   │   ├── ivector/
│   │   │   ├── final.dubm
│   │   │   ├── final.ie
│   │   │   ├── final.mat
│   │   │   ├── global_cmvn.stats
│   │   │   ├── online_cmvn.conf
│   │   │   └── splice.conf
│   │   └── README
│   ├── hey_jarvis.ppn
│   └── requirement.txt
├── data/
│   ├── credentials.json
│   ├── memory.json
│   ├── preferences.json
│   ├── todo.json
│   ├── token.json
│   ├── users.json
│   └── workflows.json
├── frontend/
│   ├── index.html
│   └── style.css
└── workspace/
    └── poem.txt
```
