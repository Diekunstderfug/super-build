# Third-party notices

This project adapts concepts from the following MIT-licensed reference works. The template wording is newly authored; these notices retain attribution for the reviewed sources.

The problem-framing method also credits Design Council's [Framework for Innovation](https://www.designcouncil.org.uk/resources/framework-for-innovation/) under the source's stated [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. Its divergent/convergent thinking is explained and adapted in original wording; no source diagram is reproduced. External PDF skills and tools are linked in the documentation, not bundled, and retain their own terms.

## Multica Engineer Practices

Super Build is based on [Multica Engineer Practices](https://github.com/gcgloven/multiagent-engineer-practices/tree/9faee7f83c634db6c05ec5efb54c0e2b69c5a835). The following license applies to the upstream work.

MIT License

Copyright (c) 2026 Multica Engineer Practices contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Skills For Real Engineers — Matt Pocock

Source: [upstream repository](https://github.com/mattpocock/skills) · [MIT license](https://github.com/mattpocock/skills/blob/main/LICENSE). Source and license checked 2026-11-02.

MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Multica Best Practices

Source: [upstream repository](https://github.com/it235/multica-best-practices) · [MIT license](https://github.com/it235/multica-best-practices/blob/main/LICENSE). Source and license checked 2026-11-02. The method-level mapping is documented in [docs/skill-design.md](docs/skill-design.md).

MIT License

Copyright (c) 2026 Multica Squad Playbook Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.


## ub-mode and quality toolkits

The `ub-coding`, `ub-review` and `ub-design` methods are scoped adaptations informed by [unclebob/ub-mode](https://github.com/unclebob/ub-mode/tree/3da62bf3fcfd2034de41f30d920d2739e566171f) ([MIT license](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/LICENSE), checked 2026-12-02). The specific upstream [SKILL.md at that commit](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md) is the evidence reference recorded in `toolkits.lock.json` and in each adapting skill.

MIT License

Copyright (c) 2026 Robert C. Martin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

The optional host bootstrap fetches Crapper, Dryer and Mutator at the exact revisions in `toolkits.lock.json`. Their source checkouts retain their own Zero-Clause BSD license files under the installed environment's `sources` directory. Python dependencies retain their individual distribution licenses; they are installed from the pinned requirements, not copied into this repository's source. UML Viewer is referenced as an optional future integration and is not installed.

## gstack — Garry Tan

The headless `PreToolUse` guardrail pattern (which in earlier revisions of this repository lived under `multica_collab.py guard-hook`, combining destructive shell/Git command interception with edit-path boundary locks and `hookSpecificOutput.permissionDecision`) was adapted in original Python from concepts in [garrytan/gstack](https://github.com/garrytan/gstack) ([MIT license](https://github.com/garrytan/gstack/blob/main/LICENSE), checked 2026-12-06; specifically the `/careful` and `/freeze` guardrail patterns, converted from interactive `"ask"` / single-directory allowlist to headless `"deny"` + locked-redline denylist for Multica daemon runs). No source code or runtime dependencies (such as Bun) from `gstack` are copied into this repository.

MIT License

Copyright (c) Garry Tan / gstack contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Oh My Pi (omp) — advisor

The `Advisor` role (`agents/advisor.md`) and the asynchronous Advisor shadow review (`agents/lead.md`, `squads/rsi-loop.md`, `skills/rsi-cycle/SKILL.md`) adapt concepts and prompt principles from [can1357/oh-my-pi](https://github.com/can1357/oh-my-pi) ([MIT license](https://github.com/can1357/oh-my-pi/blob/main/LICENSE), checked 2026-12-11; specifically `packages/coding-agent/src/prompts/advisor/system.md`, `packages/coding-agent/src/prompts/advisor/advise-tool.md`, and the `session-advisors` review loop): one asynchronous advisor per executor session reviewing transcript deltas, out-of-band advisory delivery at the next boundary without an extra executor turn, blocker-only interrupts with severity-routed steering, empty-acknowledgment suppression (silent pass), the three-level `nit`/`concern`/`blocker` severity scale, `"weigh, don't blindly obey"` framing, silence-by-default preference, read-only 2–3 step inspection budget, per-review note cap, no re-raising of already-delivered notes (unless new evidence escalates to `blocker`), no policing of user intent/ceremony or unsolicited backwards-compatibility objections, and post-rejection cooldown.

MIT License

Copyright (c) 2025 Mario Zechner
Copyright (c) 2025-2026 Can Bölük
Copyright (c) 2026 Stencil Labs, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
