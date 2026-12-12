import os 
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()

client=OpenAI(
    base_url=os.getenv("base_url"),
    api_key=os.getenv("api_key")
)

EMBED_MODEL=os.getenv("EMBED_MODEL")
KB_FOLDER=os.getenv("KB_FOLDER")
# getting the embedding of a text from embedding model
def get_embedding(text):
    response=client.embeddings.create(
        model=os.getenv("EMBED_MODEL"),
        input=text,
    )
    return response.data[0].embedding
import numpy as numpy

#cosine similairty for semantic search.
def cosine_similarity(A,B):
     dotproduct=numpy.dot(A,B)
     lA=numpy.linalg.norm(A)
     lB=numpy.linalg.norm(B)
     return dotproduct/(lA*lB)
#first we will load the documents. 
def load_documents(folder=KB_FOLDER):
    #this will take kb folder in input and create a document array of dictionary with name and text .
    documents=[]

    for filename in sorted(os.listdir(folder)):
        if not filename.endswith(".txt"):
            continue

        path=os.path.join(folder,filename)
        with open(path , "r" , encoding="utf-8")as f:
            documents.append(
                {
                    "source": filename ,
                    "text"  :f.read()
                }
            )
    return documents
# rn documents is "filename":"content"
#now we want to make embedding vector of documents and add it to the documents array . 
# so we wanna make it like this "filename":"content":"embedding vvector values"
# add embeddings in the document
def add_embeddings(documents):
    for doc in documents:
        vector=get_embedding(doc["text"])
        doc["vector"]=vector#appending the embedding vector for each doc in the documents array .

    return documents
# get the top k most simimlar documents for a user query . 
def search(query , documents , top_k=3):
    query_vector=get_embedding(query)

    results=[]
    for doc in documents:
        score=cosine_similarity(query_vector,doc["vector"])
        results.append(
            {
                "score":float(score),
                "source":doc["source"],# file name 
                "text":doc["text"],# file ka content 
                "size":len(doc["text"]),# size of text/
            }
        )

    #now sort the result on the basis of cosine similairty score in decreaasing order 
    #and return the top k from that.
    results.sort(key=lambda rec: rec["score"] , reverse=True)
    return results[:top_k]#this returns the topk elements from array . 

def test(user_query , documents,top_k=3):
    print(f"\nUser Query :{user_query}")

    results=search(user_query,documents,top_k)
    for r in results:
        print(f"{r['score']:.2f} - {r['source']} - {r['size']} characters")

#lets test it 
documents=load_documents()
documents=add_embeddings(documents)

print(f"We have embedded {len(documents)} documents")

user_query="How many days i will get for maternity leave ?"
test(user_query,documents,3)
