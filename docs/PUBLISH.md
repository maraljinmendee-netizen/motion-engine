# Deployment

The public source lives on main. GitHub Pages publishes from the root of gh-pages. Both branches point at the same release commit. The root index forwards to [site/](https://maraljinmendee-netizen.github.io/motion-engine/site/). No separate build service, proprietary domain or browser editor is required.

To publish changes, review the diff and all binary assets for rights, remove secrets and private paths, run tests, refresh the checksums and commit only intended files. Push main, then fast-forward the publishing branch with `git push origin main:gh-pages`. Preserve other contributors' commits. Inspect [deployment runs](https://github.com/maraljinmendee-netizen/motion-engine/actions) and verify the player and prompt buttons in a signed-out browser. The [Pages configuration](https://github.com/maraljinmendee-netizen/motion-engine/settings/pages) should use gh-pages and / (root). Files in docs/workflows are inactive examples. Do not enable a competing publication workflow.

The backup can be served independently from the repository root (including motion/fonts and examples/edit/source) on a static HTTPS host. Keep relative paths intact. For a fork update GitHub and gallery links, regenerate prompts and checksums. Keep TLS verification enabled and use the environment's trusted CA bundle. Never store repository write tokens in scripts or gallery files.

Checksum refresh from the root of a reviewed git checkout on Linux after staging the changes, with no names containing newlines:

```sh
git ls-files -z -- . ':!SHA256SUMS.txt' | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
```
