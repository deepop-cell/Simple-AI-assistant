import os 
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
load_dotenv()

client=OpenAI(
    base_url=os.getenv("base_url"),
    api_key=os.getenv("api_key")
)

EMBED_MODEL=os.getenv("EMBED_MODEL")
BASE_DIR = Path(__file__).parent
KB_FOLDER = BASE_DIR / os.getenv("KB_FOLDER")
VECTOR_STORE_FILE = BASE_DIR / os.getenv("VECTOR_STORE_FILE")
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
# add embeddings in the chunks.
def add_embeddings(chunks):
    for chunk in chunks:
        vector=get_embedding(chunk["text"])# embedding nikalo har chunk ka 
        chunk["vector"]=vector# ab ek aur field add krke embedding store kro chunks mai 
        # chunks mai pehle source , chunk_id , text hee tha ab embedding vector add krdia hai .

    return chunks

def chunk_document(document):
    #it takes one file and creates mutliple chunks from it .
    chunks=[]
    chunk_id=1 
    for part in document["text"].split("\n\n"):# splits on the basis of \n\n(space between two lines )..
        part=part.strip()#this removes the extra space in the part.
        if part:# if we are gettig a valid non empty chunk.
            chunks.append(
                {
                    "source":document["source"],
                    "chunk_id":chunk_id,
                    "text":part,
                }
            )
            chunk_id+=1

    return chunks # this now has all the chunks(for this one docuemnt) stored as source from where they came , chunk id and their content (chunked ).


def create_chunks():
    docuemnts=load_documents()
    chunks=[]
    for doc in docuemnts:# ek ek karke sare files ko bhejenge chunking ke liye .
        chunks.extend(chunk_document(doc))

    return chunks # this now has chunking stored of all the files ( not one , all).


#saving our chunks in a file so that we dont need to make chunks , embedding again and again when we open it . 
import json
def save_vector_store(chunks):
    with open(VECTOR_STORE_FILE,"w",encoding="utf-8") as f:# opening the file in write mode . 
        json.dump(chunks , f , indent=4)# stores the chunks in the file
# this encoding =utf 8 is a stndard dictionary for reading the documents, because computer reads in bytes 
# and it can be different for windows and mac , so we need a universal standsrd for reading . 


def load_vector_store():
    with open(VECTOR_STORE_FILE,"r",encoding="utf-8")as f:# opening the file in the read only mode 
        return json.load(f)#returns the chunks 


def load_chunks():
    if os.path.exists(VECTOR_STORE_FILE):
        chunks=load_vector_store()
        print(f"loaded {len(chunks)} chunks from the  {VECTOR_STORE_FILE}")

    else:
        chunks=create_chunks(chunks)
        chunks=add_embeddings(chunks)
        save_vector_store(chunks)
        print(f"Created and embedded {len(chunks)} into {VECTOR_STORE_FILE}")

    return chunks
chunks=load_chunks()
# get the top k most simimlar chunks for a user query . 
def search(query  , top_k=3):
    query_vector=get_embedding(query)

    results=[]
    for chunk in chunks:
        score=cosine_similarity(query_vector,chunk["vector"])
        results.append(
            {
                "score":float(score),
                "source":chunk["source"],# file name 
                "text":chunk["text"],# file ka content 
                "chunk_id":chunk["chunk_id"],
                "size":len(chunk["text"]),# size of text/
            }
        )

    #now sort the result on the basis of cosine similairty score in decreaasing order 
    #and return the top k from that.
    results.sort(key=lambda rec: rec["score"] , reverse=True)
    return results[:top_k]#this returns the topk elements from array .