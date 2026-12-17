# Security policy

Report a vulnerability privately: open this repository's **Security** tab and choose **Report a vulnerability**. Please do not open a public issue. Reports are acknowledged within seven days; the aim is a fix or a documented mitigation within ninety.

In scope: every package here, above all the parsers that read untrusted input (`safetensors`, `gguf`, the tokenizers, `pydantic_ai`'s wire decoding), and the Qwen server. A problem in the compiler or runtime goes to [osprey's security policy](https://github.com/Nimblesite/osprey/blob/main/SECURITY.md).
