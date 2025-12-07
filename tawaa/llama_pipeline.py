import re
try:
    import xllamacpp as xlc
    Llama = "xlc"
except:
    print("ERROR: Could not load Llama.")
    Llama = None
from txtai import Embeddings
from pathlib import Path
from tawaa.utils import TimeIt
#from modules.util import url_to_filename, load_file_from_url
#from shared import path_manager, settings, local_url
import json

def llama_names():
        names = []
        folder_path = Path("llamas")
        for path in folder_path.rglob("*"):
            if path.suffix.lower() in [".txt"]:
                f = open(path, "r", encoding='utf-8')
                name = f.readline().strip()
                names.append((name, str(path)))
        names.sort(key=lambda x: x[0].casefold())
        return names

def run_llama(system_file, prompt):
        if Llama == None:
            return "Error: There is no Llama"
        name = None
        sys_pat = r"system:.*\n\n"
        system = re.match(sys_pat, prompt, flags=re.M|re.I)
        if system is not None: # Llama system-prompt provided in the ui-prompt
            name = "Llama"
            system_prompt = re.sub(r"^[^:]*: *", "", system.group(0), flags=re.M|re.I)
            prompt = re.sub(sys_pat, "", prompt)
        else:
            try:
                file = open(system_file, "r", encoding='utf-8')
                name = name if name is not None else file.readline().strip()
                system_prompt = file.read().strip()
            except:
                print(f"LLAMA ERROR: Could not open file {system_file}")
                return prompt

        llama = pipeline()
        llama.load_base_model()

        with TimeIt(""):
            print(f"# System:\n{system_prompt.strip()}\n")
            print(f"# User:\n{prompt.strip()}\n")
            print(f"# {name}: (Thinking...)")
            try:

                ret = llama.llm.handle_completions(
                    {
                        "max_tokens": 4096,
                        "prompt": system_prompt + "\n\n" + prompt,
                    }
                )
                res = ret['choices'][0]['text']
            except Exception as e:
                print(f"LLAMA ERROR: {e}")
                res = prompt

            print(f"{res.strip()}\n")

        del llama.llm
        llama.llm = None

        return res

class pipeline:
    can_do = "llama"

    llm = None
    embeddings = None
    embeddings_hash = ""

    def parse_gen_data(self, gen_data):
        return gen_data

    def load_base_model(self):
        from tawaa.shared import settings

        localfile = settings.default_settings.get("llama_localfile", "Qwen2.5-7B-Instruct-abliterated-v2.Q4_K_M.gguf")
        llm_path = Path("models/llm") / localfile
        with TimeIt("Load LLM"):
            print(f"Loading {localfile}")

            params = xlc.CommonParams()
            params.prompt = ""
            params.model.path = str(llm_path)
            params.n_predict = int(settings.default_settings.get("llm_n_predict", -1))
            params.n_ctx = int(settings.default_settings.get("llm_n_ctx", 2048))
            params.n_gpu_layers = int(settings.default_settings.get("llm_n_gpu_layers", -1))
            params.ctx_shift = True
            params.cpuparams.n_threads = 4
            params.cpuparams_batch.n_threads = 2
            params.endpoint_metrics = False
            params.use_jinja = True

            self.llm = xlc.Server(params) # FIXME hide output?

        self.embeddings = None

    def index_source(self, source):
        if self.embeddings == None:
            self.embeddings = Embeddings(content=True)
            self.embeddings.initindex(reindex=True)

        match source[0]:

            case "url":
                print(f"Read {source[1]}")
                filename = load_file_from_url(
                    source[1],
                    model_dir="cache/embeds",
                    progress=True,
                    file_name=url_to_filename(source[1]),
                )
                file = open(filename, "r", encoding='utf-8')
                data = file.read()
                file.close()

                if source[1].endswith(".md"):
                    data = data.split("\n#")
                elif source[1].endswith(".txt"):
                    data = data.split("\n\n")

            case "text":
                data = source[1]

            case _:
                print("WARNING: Unknown embedding type {source[0]}")
                return

        if data:
            self.embeddings.upsert(data)


    def process(self, gen_data):
        from tawaa.shared import scheduler, settings

        if Llama == None:
            return "Error: There is no Llama"

        scheduler.add_result(
            gen_data["task_id"],
            "preview",
            gen_data["history"] + [{"role": "assistant", "content": "🤔"}]
        )

        if self.llm == None:
            self.load_base_model()

        # load embeds?
        # FIXME should dump the entire gen_data["embed"] to index_source() and have it sort it out
#        embed = json.loads(gen_data['embed'])
#        if self.embeddings_hash != str(embed):
#            self.embeddings_hash = str(embed)
#            self.embeddings = None
#        if embed:
#            if not self.embeddings: # If chatbot has embeddings to index, check that we have them.
#                for source in embed:
#                    self.index_source(source)
#        else:
#            self.embeddings = None

        system_prompt = gen_data["system"]

        h = gen_data["history"]

#        if self.embeddings:
#            q = h[-1]["content"]
#            context = "This some context that will help you answer the question:\n"
#            for data in self.embeddings.search(q, limit=3):
#                #if data["score"] >= 0.5:
#                context += data["text"] + "\n\n"
#            system_prompt += context

        chat = [{"role": "system", "content": system_prompt}]
        history_len = settings.default_settings.get("llm_chat_history", 7) # Keep the some of the last messages in the discussion.
        history_len = -history_len if len(h) > history_len else -len(h)
        for idx in range(history_len, 0):
            c = h[idx].copy()
#            c['content'] = re.sub('!\\[Image\\]\\([^(]*\\)', '', c['content']) # Remove Image-markdown from LLM input
            chat.append(c)

        print(f"Thinking...")
        with TimeIt("LLM thinking"):
            result = {
                "text": "",
            }

            def callback(chunk):
                for part in chunk:
                    try:
                        delta = part['choices'][0]['delta']['content']
                    except:
                        delta = None
                    if delta is not None:
                        result['text'] += delta

                    scheduler.add_result(
                        gen_data["task_id"],
                        "preview",
                        gen_data["history"] + [{"role": "assistant", "content": result['text']}]
                    )

            self.llm.handle_chat_completions(
                {
                    "stream": True,
                    "messages": chat,
                },
                lambda d: callback(d),
            )

            text = result['text']

        scheduler.add_result(
            gen_data["task_id"],
            "results",
            text
        )

        return text
