"""Small local intent classifier, trained only on authored paraphrases."""
from functools import lru_cache
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

EXAMPLES = {
 "updates":["did anyone respond to my application","track my applications","where have I applied","have I been shortlisted","what is my application status","any news on my submissions"],
 "openings":["find jobs","which openings suit me","where can I work","what positions are available","suggest roles","any vacancies","what jobs should I apply to"],
 "gaps":["what skills am I missing","how do I improve my chances","what should I learn next","what gaps do I have","what do I need to study","how can I upskill"],
 "why":["why is my match low","how did I get this score","explain my percentage","why did I get this rating","explain the match"],
 "queue":["who needs review","who is waiting","any pending applications","what needs my attention","which candidates have not been reviewed"],
 "pipeline":["show hiring summary","how many applicants","how many applied","summarize my hiring pipeline","how are my openings doing"],
 "resume":["where can I upload my resume","how to add my cv","can I update my resume","how to upload a pdf","edit my profile"],
 "social":["whats up","how are you","hey there","hello pip","good morning","hi pip","what's up","how is it going","hey pip","hello there"],
}
@lru_cache(maxsize=1)
def train():
    rows=[(q,label) for label, questions in EXAMPLES.items() for q in questions]
    x,y=zip(*rows)
    return make_pipeline(TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5)),LinearSVC(random_state=0)).fit(x,y)

def infer(text):
    model=train()
    scores=model.decision_function([text])[0]
    idx=scores.argsort()
    if scores[idx[-1]]-scores[idx[-2]]<0.32:
        return None
    return str(model.classes_[idx[-1]])
