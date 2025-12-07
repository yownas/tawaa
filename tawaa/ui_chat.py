import gradio as gr
from tawaa.shared import scheduler

def llama_get_assistants():
    return ["Tawaa"]

def llama_get_text(message):
    return "", message

def llama_respond(message, system, chat_history):
    chat_history.append({"role": "user", "content": message})

    gen_data = {
        "task_type": "llama",
        "system": system,
        "history": chat_history,
    }

    # Add work
    task_id = scheduler.add_task(gen_data.copy())

    # Wait for result
    finished = False
    while not finished:
        flag, product = scheduler.task_result(task_id)
        if flag == "preview":
            yield product
        elif flag == "results":
            finished = True

    chat_history.append({"role": "assistant", "content": product})
    yield chat_history


def create_chat():
    def _llama_select_assistant(bot):
        bot = {
            "chatstart": [
                dict(
                    role="assistant",
                    content="Hello.",
                )
            ],
            "avatar": None,
            "name": "Tawaa AI",
            "system": "all knowing bot in a dying apocalyptic world wait for the world to end.",
        }
        return bot

    with gr.Blocks() as app_chat:
        with gr.Row():
            with gr.Column(scale=3), gr.Group():
                default_bot = "tawaa_ai"
                llama_chat = gr.Chatbot(
                    label="",
                    show_label=False,
                    height=600,
                    avatar_images=None,
                    feedback_options=None,
                    feedback_value=None,
                    buttons=['share', 'copy', 'copy_all'],
                    allow_file_downloads=True,
                    value=_llama_select_assistant(default_bot)["chatstart"],
                )
                llama_msg = gr.Textbox(
                    show_label=False,
                )
                llama_sent = gr.Textbox(visible='hidden')
            with gr.Column(scale=2), gr.Group():
                llama_avatar = gr.Image(
                    value=_llama_select_assistant(default_bot)["avatar"],
                    label=_llama_select_assistant(default_bot)["name"],
                    height=400,
                    width=400,
                    show_label=True,
                )
                with gr.Row():
                    llama_assistants = gr.Dropdown(
                        choices=llama_get_assistants(),
                        value=_llama_select_assistant(default_bot)["name"],
                        show_label=False,
                        interactive=True,
                        scale=7, 
                        allow_custom_value=True,
                    )
                    llama_reload = gr.Button(
                        value="↻",
                        scale=1,
                    )
                llama_system = gr.Textbox(
                    visible='hidden',
                    value=_llama_select_assistant(default_bot)["system"],
                )
#                llama_embed = gr.Textbox(
#                    visible='hidden',
#                    value=_llama_select_assistant(default_bot)["embed"],
#                )

        llama_msg.submit(
            fn=llama_get_text,
            inputs=[llama_msg],
            outputs=[llama_msg, llama_sent]
        ).then(
            fn=llama_respond,
            inputs=[llama_sent, llama_system, llama_chat],
            outputs=[llama_chat]
        )

    return app_chat

