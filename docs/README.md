# Plugin guides

Pick a job. Each guide starts with an example you can inspect before installing anything.

| I want to… | Start here | Try an example |
| --- | --- | --- |
| Remove false starts, hide screen details and prepare a release | [Video Pipeline](video.md) | [Read the paper edit](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html#edit) |
| Turn a brief into an offline talk with speaker notes | [Presentation Pipeline](presentations.md) | [Play the deck](https://jedbjorn.github.io/ai-plugins/examples/deck/) |
| Have a second agent check a precise change | [GSD](gsd.md) | [Follow a review](https://jedbjorn.github.io/ai-plugins/#gsd) |
| Answer a lot of questions without stopping the chat | [A-Lotta](a-lotta.md) | [Answer a sample batch](https://jedbjorn.github.io/ai-plugins/#a-lotta) |
| Find out what I decided and settle conflicts | [WTF](wtf.md) | [Settle a conflict](https://jedbjorn.github.io/ai-plugins/#wtf) |
| See where a large project stands | [State](state.md) | [Read a sample status](https://jedbjorn.github.io/ai-plugins/#state) |

## Getting set up

- [Match a plugin to your platform](../README.md#find-your-plugin)
- [Copy an install prompt for your agent](../README.md#install-with-your-agent)
- [Check your installation or fix a missing plugin](install.md)
- [See what runs locally and what can leave the machine](install.md#privacy)
- [See what ran on each platform](../tests/platform-checks.md)

## Inside the repository

- **Video Pipeline** · [macOS and Linux reference](../plugins/arch-linux/video-pipeline/REFERENCE.md) · [Windows reference](../plugins/windows/video-pipeline-windows/REFERENCE.md) · [Example transcript and edit](examples/video)
- **Presentation Pipeline** · [macOS and Linux reference](../plugins/arch-linux/presentation-pipeline/REFERENCE.md) · [Windows reference](../plugins/windows/presentation-pipeline-windows/REFERENCE.md) · [Example deck and artwork](examples/deck)
- **GSD** · [Host and recovery reference](../plugins/gsd/REFERENCE.md) · [Platform tests](../tests/platform-checks.md) · [Historical host checks](../tests/gsd-host-checks.md)

For contributors, see [packaging, site builds and counters](maintainers.md) and the [installation reference for agents](agent-install.md).
