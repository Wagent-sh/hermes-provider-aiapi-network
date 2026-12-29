# AI API for Hermes Agent

Adds AI API (aiapi.network) to [Hermes Agent](https://github.com/NousResearch/hermes-agent) as a model provider. AI API is a hosted API that serves models from several labs through an OpenAI-compatible endpoint, with prepaid credit and optional monthly limits on each key or sub-key. It is not AI/ML API (aimlapi.com), which is a different company.

Needs Hermes Agent 1.1.0 or later.

## Install

```bash
hermes plugins install wagent-sh/hermes-provider-aiapi-network --enable
hermes model
```

Pick **AI API (aiapi.network)**, paste a key from https://aiapi.network/keys?new=1, keep the address Hermes shows and choose a model. Hermes keeps the key as `AI_API_KEY`.

For one chat:

```bash
hermes chat --provider aiapi-network -m MODEL_ID
```

## What it does

- The list shows the text models your key may use that can call tools. You can type any other model id.
- Hermes gets each model's context length from the same list, so it shortens a long chat at the right time.
- It sets no default model. Hermes also uses the model you pick for its own small tasks, such as chat titles, unless you choose another one in Hermes. Those requests cost credit too.
- `/reasoning` has no effect yet: the plugin does not send a reasoning level.

## What leaves your computer

- **Chat requests.** Your prompts, the chat so far, tool definitions, tool results and your key go to `https://api.aiapi.network/v1`. Hermes sends them with its own client.
- **Model list.** The plugin sends `GET https://api.aiapi.network/v1/models` with your key when Hermes asks for the list or for a context length. It does not follow redirects. Hermes can also read the same address itself, with your key.
- **After that.** From our [privacy policy](https://aiapi.network/privacy): "To answer a request, we send its content to independent AI providers: a company that passes requests on, and the companies that run the models. We do not send them your name, email address or internet address." We do not store your prompts, files or answers. Some of those companies keep content for a time. You cannot choose the country where a request is answered.
- **Nothing else.** No telemetry, no self-update, no files read or written, no commands, no background process, no Python dependencies.

If you set another address for this provider in Hermes, both kinds of request go there instead.

## Spending

- Requests use prepaid credit. Automatic top-up is off until you turn it on.
- You can give a key a monthly limit. Every request is checked against it before it starts. Once the limit is reached, further requests are refused with `402 key_limit_reached`. A changed limit can take a few seconds to apply, and a request that is already running still finishes. Hermes may word this answer as "out of credits": raise the key's limit, or wait for the 1st of the month (00:00 UTC).
- A key only for Hermes keeps its cost apart, and you can pause that key on its own.

How limits work: https://docs.aiapi.network/limits. Prices: https://aiapi.network/pricing.md.

## Who runs it

Wagent, LLC, 131 Continental Dr, Suite 305, Newark, DE 19713, United States, runs AI API and maintains this plugin. AI API is independent: it is not affiliated with any model lab or with Nous Research.

[Terms](https://aiapi.network/terms) · [Privacy](https://aiapi.network/privacy) · [Status](https://aiapi.network/status) · support@aiapi.network

## Tests

With a Hermes Agent 1.1.0 or later checkout, and its own Python:

```bash
PYTHONPATH=/path/to/hermes-agent /path/to/hermes-agent/scripts/hermes-python -m unittest discover -s tests
hermes plugins validate . --require-sdk --install-deps
```

MIT license.
