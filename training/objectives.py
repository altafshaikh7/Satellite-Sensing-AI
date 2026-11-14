"""Safe answer-only labels and deterministic task-balanced ordering."""
import random

def answer_labels(full,prompt,special_ids):
    if full[:len(prompt)]!=prompt:raise ValueError('Chat template prefix mismatch; cannot safely mask answer-only loss')
    labels=[-100]*len(prompt)+[v if v not in special_ids else -100 for v in full[len(prompt):]]
    if all(v==-100 for v in labels):raise ValueError('No answer tokens remain')
    return labels

def sample_order(records,seed,step,count):
    groups={}
    for record in records:groups.setdefault(record.task,[]).append(record)
    if not groups:raise ValueError('Training split is empty')
    rng=random.Random(seed+step);tasks=sorted(groups)
    return [rng.choice(groups[rng.choice(tasks)]) for _ in range(count)]

def prompt(record):
    text=record.question
    if record.task=='binary':text+='\nReturn exactly yes or no.'
    if record.task=='mcq':text+='\nReturn exactly one of these answer texts:\n'+'\n'.join(record.options)
    if record.task=='caption':text+='\nDescribe only visually observable content; do not infer location, date or climate.'
    if record.task=='change_vqa':text='First image: before. Second image: after.\n'+text
    return [{'role':'user','content':[{'type':'image'} for _ in record.images]+[{'type':'text','text':text}]}]

def score(records,predictions):
    from collections import Counter
    counts=Counter();correct=Counter();valid=Counter()
    for r in records:
        counts[r.task]+=1;p=predictions.get(r.id,'').strip()
        ok=bool(p) and (r.task!='binary' or p in ('yes','no')) and (r.task!='mcq' or p in r.options)
        valid[r.task]+=int(ok)
        correct[r.task]+=int(ok and p.casefold()==r.answer.strip().casefold())
    return {task:{'samples':n,'valid_answer_rate':valid[task]/n,'exact_match':correct[task]/n if task!='caption' else None} for task,n in counts.items()}
