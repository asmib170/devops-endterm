# Python environment troubleshooting

## Symptom

Installing the web dependencies produced a warning about a ROS package.
The first requirements.txt also contained unrelated ROS dependencies.

## Diagnosis

The active Python executable belonged to the project virtual environment,
and pyvenv.cfg contained include-system-site-packages = false.
However, printenv PYTHONPATH showed directories under /opt/ros/jazzy.
Python was discovering additional packages through that environment variable.

## Resolution

I ran unset PYTHONPATH in the project terminal, then ran:
    
    python -m pip check
    python -m pip freeze > requirements.txt

The dependency check reported no broken requirements.
The regenerated file contained only the web application's dependencies.

## Scope

Unsetting PYTHONPATH affected the current shell session and its future child
processes. It did not remove ROS or modify the shell startup configuration.
A new terminal may load the ROS environment again.

## Lesson

A virtual environment does not automatically ignore PYTHONPATH.
I need to check the inherited environment as well as the Python executable.
