# Plugin Authoring Guide for Uzefull Userbot

Welcome! Developing external plugins for **Uzefull** is straightforward, clean, and fully supported by hot reloading.

---

## 🚀 Creating Your First Plugin

To create a new plugin, place a Python file inside the `./plugins/` directory (e.g. `./plugins/hello.py`).

```python
from telethon import events
from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command, listener, cooldown
from userbot.core.security import PermissionLevel
from userbot.core.database import SettingsService

class HelloPlugin(BaseModule):
    name = "HelloPlugin"
    version = "1.0"
    author = "Your Name"
    description = "A sample custom plugin for Uzefull"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("hello", description="Say hello to a user", permission=PermissionLevel.OWNER)
    async def hello_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        name = " ".join(args) or "World"
        await event.reply(f"👋 **Hello, {name}!**")

    @listener(events.NewMessage)
    async def auto_react(self, event: events.NewMessage.Event) -> None:
        # Custom event listener logic
        pass
```

---

## 🛠️ Framework Abstractions

### 1. Command Decorator (`@command`)
```python
@command(
    name="mycmd",
    aliases=["mc", "myalias"],
    description="Command description",
    permission=PermissionLevel.OWNER,  # PermissionLevel.MEMBER, SUDO, OWNER
    usage=".mycmd <arg>"
)
async def my_command_handler(self, event: events.NewMessage.Event, *args: str) -> None:
    ...
```

### 2. Event Listeners (`@listener`)
```python
@listener(events.NewMessage, priority=50)
async def message_handler(self, event: events.NewMessage.Event) -> None:
    ...
```

### 3. Cooldown Throttling (`@cooldown`)
```python
@command("ping")
@cooldown(seconds=5)
async def ping_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
    ...
```

### 4. Database Storage (`SettingsService`)
```python
# Key-Value Storage
await SettingsService.set("my_key", "value")
val = await SettingsService.get("my_key", default="fallback")

# User-Scoped Settings
await SettingsService.set_user(user_id, "approved", "1")
is_app = await SettingsService.get_user(user_id, "approved")
```

---

## 📦 Installing Plugins via Telegram
Users can install your plugin directly in Telegram using:
`.install` (replying to `plugin.py`) or `.uninstall <plugin_name>`!
