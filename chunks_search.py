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
# get the top k most simimlar chunks for a user query . 
def search(query , chunks , top_k=3):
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


def test(user_query , chunks,top_k=3):
    print(f"\nUser Query :{user_query}")

    results=search(user_query,chunks,top_k)
    for r in results:
        print(f"{r['score']:.2f} - {r['source']} - {r['size']} characters")
        print(f"text:{r['text']}\n")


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
#lets test it 
chunks=[]
if os.path.exists(VECTOR_STORE_FILE):# checking if we already have chunks stored in our file or not 
    chunks=load_vector_store()
    print(f"Loaded {len(chunks)} from the vector store file {VECTOR_STORE_FILE}")
else:
    # no file is stored so we need to create chunks , embeddings and store it in the file .
    chunks=create_chunks()
    chunks=add_embeddings(chunks)# this adds embedding to the chunks 
    save_vector_store(chunks)# storing the chunks alon with embedding in our file . for future use.
    print(f"Created and embedded {len(chunks)} and saved them to  vector store file {VECTOR_STORE_FILE} ")

print(f"We have embedded {len(chunks)} chunks from our Knowledge Base")

user_query="What are the benefits of Maternity leave?"
test(user_query,chunks,3)
