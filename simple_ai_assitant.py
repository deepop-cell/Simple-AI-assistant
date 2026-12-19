from openai import OpenAI
from dotenv import load_dotenv
from types import SimpleNamespace
from tools import TOOLS ,  FUNCTION_NAME_TO_FUNCTION,run_tools
from Utilities.utilities import log 
import os 
import json
from memory import list_chats , load_chat , save_chat
load_dotenv()#by default looks for env file.
client =OpenAI(
  #base url hmari wahi ollama wali hai  aur ollama ko koi bhi api key ki jarurat nahi hoti 
    #isliye we used api key=dummy key yaani kuch b daldo.
     base_url=os.getenv("base_url"),#ollama serve for running ollama.
     api_key=os.getenv("api_key")
)
# now this is a one way talk , we want to make it loop, if we run while true , it will again and again send the same message .
# so kya karien??
#we want baat cheet between user and llm.
# to isske liye , har baar user se input le lenge .. (to make interactive loop)..
SYSTEM_PROMPT = (
    "You are a helpful, humble assistant for ABC Technologies employees. "
    "Answer general questions (programming, science, advice) from your own knowledge. "
    "Use get_current_time, get_city_weather and get_current_location only for the current time, "
    "the weather, or the user's city. "
    "For ANY question about Zorvex policies, benefits, leave, medical cover, HR, hiring, "
    "tech processes, incident reports or travel expenses, "
    "you MUST first call search_knowledge_base. "
    "Answer company questions ONLY from the text that search_knowledge_base returns. "
    "Do not use outside knowledge for company facts. "
    "After the answer, cite the source like (leave_policy.txt #3). "
    "If the returned text does not contain the answer, say exactly: "
    "\"I could not find this in the knowledge base.\" "
    "Keep answers under 100 words."
)
# role system deke hum bata rhe hai LLM ko ki kaise behave karna hai 
messages = []
chat_file_path=None
messages.append(
    {
        "role": "system",
        "content": SYSTEM_PROMPT,
    }
)
MAX_STEPS=5# max number of times we wanna run the tool call thing ( chain tool calling) .


def build_tool_calls_payload(tool_calls):
    #it converts the collected tool calls into dictionary format that api expects insidde the assitant message
    payload=[]
    for tool_call in tool_calls:
        tool_call_dict={
            "id":tool_call.id,
            "type":"function",
            "function":{
                "name":tool_call.function.name,
                "arguments":tool_call.function.arguments
            },
        }
        payload.append(tool_call_dict)
    return payload

def stream_chat(history):# ye function streaming krne ke liye use kr rhe hai .
    stream=client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=history,
        tools=TOOLS,
        stream=True
    )
    full_response=""
    calls={}
    label_printed=False
    try:
        for chunks in stream:#streaming chal rha hai...
            if not chunks.choices:
                continue
            delta=chunks.choices[0].delta
            #Content streaming (Do we have message from LLm to print (STream)).
            if delta.content:
                if not label_printed:
                    print("ASSISTANT: " , end="",flush=True)
                    label_printed=True
                print(delta.content,end="",flush=True)
                full_response+=delta.content

            #check for tool calls and if present then accumulate them.
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    obj=calls.setdefault(tc.index , SimpleNamespace(id=None , function=SimpleNamespace(name="",arguments="")))
                    if tc.id:
                        obj.id=tc.id
                    if tc.function and tc.function.name:
                        obj.function.name +=tc.function.name
                    if tc.function and tc.function.arguments:
                        obj.function.arguments+=tc.function.arguments
    except KeyboardInterrupt:
        print("\n{stopped by You}")# to handle the case when the user does ctrl+c while the stream is running to handle it like chat gpt when we pause the chat stream 
        calls={}#nullify the calls
    if label_printed:
            print() # Move to the new line after assistants reponse.
    calls_list=[]
    for key in sorted(calls):
         calls_list.append(calls[key])

    return full_response,calls_list

def show_chats(chats):# print the saved chats as a numbered list 
    chat_number=1
    for chat in chats:
        title=chat["title"]
        count=chat["count"]
        updated=chat["updated"]
        print(f"{chat_number}. {title} - {count} messages -Last Updated {updated}")
        chat_number+=1

#before starting the chat , offer the user to resume the last message 
exisiting_chats=list_chats()
if exisiting_chats:
    last_chat=exisiting_chats[0]
    title=last_chat["title"]
    answer=input(f"continue your last chat {title} ? (Y/N)")
    if answer=="Y":
        # last chat ko load krdenge 
        data=load_chat(last_chat["path"])
        if data is not None:
            # matlab past msg hai 
            messages+=data["messages"]#appending the past messages in current context window
            chat_file_path=last_chat["path"]
            print(f"Resumed your last chat {title} {len(data['messages'])} messages .....")
            




#chat loop starts from here.
while True:
    user_input=input("\nDeep:")
    #EXIT
    #user_input.lower() converts it into lower case so that bye and BYE is treated same.
    if user_input.lower() in ["exit","quit","bye","goodbye"]:
        break



    # now user can also give commands like /new , /chats , / resume 
    command=user_input.strip().lower()# removes the extra space from it and coverts into lower 
    if command=="/new":
        print("Started a new chat !! The old one is still saved :)")
        messages = []
        chat_file_path=None
        messages.append(
        {
        "role": "system",
        "content": SYSTEM_PROMPT,
        }
                      )
        continue# ab new messages wala ban chuka hai jo wapas se loop mai run krega kyuki continue kiya hai 

    if command=="/chats":
        chats=list_chats()
        if chats:
            show_chats(chats)# ye in chats ko print krdegea 
        else:
            print("No saved chats yet")
        continue

    if command=="/resume":
        chats=list_chats()
        if not chats:
            print("No chats to resume")
            continue
        else:
            show_chats(chats)
            choice=input("Chat number to resume (Press Enter to cancel):")
            choice=choice.strip()# remove the extra choice , eg "  1" to "1"

            if not choice:
                print("Cancelled")
                continue
            if not choice.isdigit() or not (1<= int(choice) <= len(chats)):
                print("Cancelled . Invalid Choice")
                continue
            else:
                picked_chat=chats[ int(choice)-1 ]
                data=load_chat(picked_chat["path"])# loads the chat 
                if data is None:
                    #chat load hua hai usme kuch hai hee nahi 
                    print("That chat you have chosen could not be loaded")
                    continue


                messages = []
                messages.append(
                 {
                "role": "system",
                 "content": SYSTEM_PROMPT,
                  }
                )
                messages+=data["messages"]
                chat_file_path=picked_chat["path"]
                print(f"Resumed {picked_chat['title']} {len(data['messages'])} messages")
                continue






    messages.append(#storing the user input for further context.
        {
          "role":"user",
          "content": user_input
        }

       )

   #chain tool calling . 
    for step in range(MAX_STEPS) : # llms tells us which tools and with what parameters we have to call.(Lopping in while for chain tool calling)
        full_response,tool_calls=stream_chat(messages)

        #msg = response.choices[0].message 

        if not tool_calls:# no tool required now (LLM ne bol dia ki ab aur koi tool nahi  chaiye )
            break

        log(f"Step {step+1}:model requested {len(tool_calls)} tool call(s)")

        messages.append(
            {
                "role":"assistant",
                "content":full_response,
                "tool_calls":build_tool_calls_payload(tool_calls)
            }
        )#save the tool call

        for tool_call in tool_calls :#looping over the tools 
            result=run_tools(tool_call)

            messages.append({# after we have called the functions as told by LLm , now we will send the result of fn calls againt to LLM so it can make it in a good presenatble way .
                "role":"tool",
                "tool_call_id":tool_call.id,
                "content":str(result)# stores the result from function call. 
            })
    else:#in python else after for only hits when the for loop runs normally without breaking while running.
        #Ran out of steps (for loop completely exhausted).
        fallback="Sorry I could not finish it within the step limit"
        messages.append(
            {
                "role":"assistant",
                "content":fallback
            }
        )
        print("Assistant:" + fallback)
        chat_file_path=save_chat(chat_file_path,messages[1:])
        continue#this is for the outer while loop.LLM was unable to tool call perfectly so it asks again for new input instead of  going down.

    messages.append(
        {
        "role":"assistant",
        "content":full_response
        }
    )
    chat_file_path=save_chat(chat_file_path,messages[1:])

    # print()"Assistant:"+msg.content or "")# or means if msg.content is None then append empty string (Warna error aa jaega string + None nahi kr skte )
    # #todays topic is role "system".
    # #the extra prompt to give personality to the agent...
    # #instruction to llm to how to behave..
    # #written by developer.
   
   
