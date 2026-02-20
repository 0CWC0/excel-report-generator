import json
import os

CONFIG_PATH=os.path.join(os.path.expanduser("~"), ".excel_report_gui_config.json")

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH,"r",encoding="utf-8") as f:
                return json.load(f)
        except Exception :
            return {}
    return {}

def save_config(config: dict):
    try:
        with open(CONFIG_PATH,"w",encoding="utf-8") as f:
            json.dump(config,f,indent=2 ,ensure_ascii=False)
    except Exception as e:
        print(f"Config save error {e}")

