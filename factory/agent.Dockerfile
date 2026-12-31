# Where the agents run: Claude Code and nothing of the project. Built from stdin, so it has no
# build context and nothing from your machine can end up inside.
FROM node:22-bookworm-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e
RUN npm install -g @anthropic-ai/claude-code@2.1.358 && claude --version
ENV DISABLE_AUTOUPDATER=1
