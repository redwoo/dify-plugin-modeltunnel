# Privacy Policy: ModelTunnel plugin for Dify

Last updated: December 12, 2026

This policy covers the ModelTunnel model provider plugin for Dify. The ModelTunnel service itself is covered by the [ModelTunnel Privacy Statement](https://modeltunnel.ai/privacy).

## What the plugin collects

The plugin does not collect, store or log any user data of its own. It has no database, writes no files and keeps nothing between requests.

## What the plugin sends, and to whom

The plugin talks to one service only: ModelTunnel at `https://modeltunnel.ai`.

- **Your ModelTunnel API key.** Dify stores it, encrypted, in your Dify workspace, like every other model provider key. The plugin sends it to ModelTunnel with each request to prove who you are. The key is never written to logs or shown in error messages.
- **Your prompts and files.** When an app runs a model, the messages, pictures and tool definitions in that request are sent to ModelTunnel so it can answer. Dify may also send an anonymous end-user id with the request.
- **Checks when you save settings.** Saving your key reads your ModelTunnel balance. Adding a custom model looks up its name in ModelTunnel's public model catalogue. Neither sends a prompt.

## What ModelTunnel does with it

Per the [ModelTunnel Privacy Statement](https://modeltunnel.ai/privacy):

- ModelTunnel does not sell your data.
- For billing, it keeps which model you called, how many tokens it used, what it cost, how long it took and when.
- To answer a request, ModelTunnel sends it to a third-party model provider (such as Anthropic, OpenAI, Google or BytePlus). That provider receives what you sent and handles it under its own terms and privacy policy.

## Your choices

- Remove the key from **Settings → Model Provider** in Dify, or uninstall the plugin, at any time.
- Delete a key on [modeltunnel.ai/api](https://modeltunnel.ai/api) to stop it working at once.
- To get a copy of your ModelTunnel data or delete your account, contact support@modeltunnel.ai.

## Contact

Questions about this policy: support@modeltunnel.ai
