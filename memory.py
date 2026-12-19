# here we will try to save our chats in some folder so we can restore them or start a new chat as required
# this will make our assistant very interactive and context switcher as chat gpt , claude are/

# i will ask the user if he want's to resume the older chat 
#/new makes a new chat while storing  prev one 
#/resume starts with a previous chat 
#/chats will list the chats of past 
# chats will  be stored by date time .json 
# it iwll have title , updated (last) and messages complete 
# note that we will not pass system prompt message in this chats. because that might overwrite the current system prompt.
import os 
import json
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()
CHAT_FOLDER=os.getenv("CHAT_FOLDER")
# list the saved chats sorted on time (most recent first).
def list_chats():
    chats=[]
    if not os.path.exists(CHAT_FOLDER):
        return [] # no chats done till now , its empty 
    else:
        for chat_file_name in os.listdir(CHAT_FOLDER):
            if not chat_file_name.endswith("json"):
                continue

            path=os.path.join(CHAT_FOLDER,chat_file_name)#appends file name to path of folder to get path of the chat of that file name 
            data=load_chat(path)# this will read and return the content in the file 
            if data is None:# if the file is corrupted , empty or  not opened
                print(f"Skipped the unreadable file {chat_file_name}")
                continue

            chats.append(
                {
                    "path":path,
                    "title":data.get("title"),
                    "updated":data.get("updated"),
                    "count":len(data["messages"])
                }
            )

# sort the chats on the basis of the time (most recent first and so on)
    chats.sort(key=lambda chat:chat["updated"],reverse=True)
    return chats

def load_chat(path):
    #this will read and return in some format 
    with open(path , "r", encoding="utf-8") as f:
         data=json.load(f)

    return data

#either this can be a new chat then create a new file , or if it was exisitng then save current one in that file
def save_chat(path , messages):
    os.makedirs(CHAT_FOLDER,exist_ok=True)# agar ye folder nahi bana hua hoga to use bana dena 
    # agar path none hai then  matlab ki new chat hai , wrna exisiting path mai save kr lenge 
    if path is None:
        filename=datetime.now().strftime("%Y-%m-%d_%H-%M-%S.")
        path=os.path.join(CHAT_FOLDER,f"{filename}.json")# path banalo uss file ka (new)

    # now lets add the data in the file 
    data={
        "title":messages[0]["content"][:50],
        "updated":datetime.now().strftime("%Y-%m-%d_%H-%M-%S."),
        "messages":messages
    }

    #with open(path , "w" , encoding="utf-8") as f:
       # json.dump(data,f,indent=2) we could have direclty saved this in the path of current file 
    # but there is one issue with it . 
    # when we open our path folder in write mode, it first clears all the content if present any in the file 
    # then it starts dumping it into our file from data 
    # if during dumping it crashes , then our original file data is also lost and also the current writing also stops

    tmp_path=path  + ".tmp"# temp file hai
    with open(tmp_path,"w",encoding="utf-8") as f:
        json.dump(data,f,indent=2)# usme is messages aur title and updated ko write kr rha 

    os.replace(tmp_path,path)# this replaces the name of tmp path with path , so first we copy our data into temp file and then name it as path .

    return path


    