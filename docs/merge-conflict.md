# Planned merge conflict

## Purpose

Practise resolving a content conflict, as required by the assignment.

## How I created it

Starting from a shared README, I changed the project-status sentence
on feature/server-deployment to describe the verified deployment.
On main, I changed the same sentence to describe the application
with deployment integration still pending.

I then ran:

    git switch feature/server-deployment
    git merge main

Git reported a content conflict in README.md because both branches
changed the same original line.

## How I resolved it

I inspected git status and git diff -- README.md.
The conflict markers separated the current branch version (HEAD)
from the incoming main version.

I replaced the marked block with a status that records the verified
application, deployment, security, and monitoring. It also distinguishes
successful setup reapplication from the pending fresh-VM test.

I staged the resolved README and this explanation, checked the staged
diff, and completed the merge commit.

## What I learned

Git can combine many independent edits automatically. When overlapping
edits conflict, I must decide the intended final content.
Staging a resolved file tells Git that I have handled its conflict.
The merge commit preserves both branches' histories.

This conflict was deliberately planned for the assignment.
