"""Fit an advisory synthetic LCM intent baseline; all prompts are synthetic."""
import argparse,json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import classification_report,accuracy_score,f1_score

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--dataset',default='intent_synthetic_dataset.json');ap.add_argument('--output',default='lcm_char_tfidf_lr_weights.json');ap.add_argument('--metrics',default='lcm_metrics.json');args=ap.parse_args()
 data=json.loads(Path(args.dataset).read_text());rows=data['records'];texts=np.array([x['text'] for x in rows]);y=np.array([x['intent'] for x in rows]);g=np.array([x['group'] for x in rows]);tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(texts,y,g))
 model=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(2,5),min_df=1,sublinear_tf=True),LogisticRegression(C=3,max_iter=1500,class_weight='balanced',random_state=42));model.fit(texts[tr],y[tr]);v=model.named_steps['tfidfvectorizer'];c=model.named_steps['logisticregression'];vocab=v.vocabulary_
 art={'schema_version':1,'artifact':'research_baseline_not_authoritative_dispatch','data_label':'synthetic author-written English intents; not user data','vectorizer':{'analyzer':'char','ngram_range':[2,5],'lowercase':True,'sublinear_tf':True,'tfidf_norm':'l2','vocabulary':vocab,'idf':v.idf_.tolist()},'classifier':{'type':'multinomial_logistic_regression','classes':c.classes_.tolist(),'coef':c.coef_.tolist(),'intercept':c.intercept_.tolist(),'C':3.0,'random_state':42}}
 Path(args.output).write_text(json.dumps(art,separators=(',',':')))
 grouped_pred=model.predict(texts[te]);challenge=data['independent_challenge']['records'];ct=np.array([x['text'] for x in challenge]);cy=np.array([x['intent'] for x in challenge]);cp=model.predict(ct)
 result={'data_label':'synthetic prompts only; not a user study','seed':42,'train_rows':len(tr),'test_rows':len(te),'grouped_test_accuracy':float(accuracy_score(y[te],grouped_pred)),'grouped_test_macro_f1':float(f1_score(y[te],grouped_pred,average='macro')),'challenge_accuracy':float(accuracy_score(cy,cp)),'challenge_macro_f1':float(f1_score(cy,cp,average='macro')),'challenge_per_class_f1':{k:float(v['f1-score']) for k,v in classification_report(cy,cp,output_dict=True,zero_division=0).items() if k in c.classes_.tolist()},'limitation':'Small synthetic paraphrase benchmark with template leakage; model is advisory, guarded deterministic dispatch remains authoritative.'}
 Path(args.metrics).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
