import install
import gradio as gr

import tawaa.ui_chat as ui_chat
import tawaa.ui_settings as ui_settings

def webui():
    app_chat = ui_chat.create_chat()
    app_settings = ui_settings.create_settings()

    main_tabs = gr.TabbedInterface(
        [app_chat, app_settings],
        ["Chat", "Settings"],
        title=None,
        analytics_enabled=False,
    )

    server_app, local_url, share_url = main_tabs.launch(
        inbrowser=False,
        theme=None,
    )

#        server_name=args.listen,
#        server_port=args.port,
#        share=args.share,
#        auth=(
#            args.auth.split("/", 1)
#            if isinstance(args.auth, str) and "/" in args.auth
#            else None
#        ),
#        favicon_path=favicon_path,
#        allowed_paths=["html", "/", path_manager.model_paths["temp_outputs_path"]]
#        + settings.get("archive_folders", []),
#        enable_monitoring=False,
#        pwa=True,
#        prevent_thread_lock=True,
#    )


if __name__ == "__main__":
    #install.setup()
    print("* Tawaa AI starting...")
    webui()
