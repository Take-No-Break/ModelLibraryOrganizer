# Model Library Organizer — guide for AI assistants

Attach this Markdown file or paste it into your AI chat. Add your MLO version, interface language, and what you want to do. The guide keeps the assistance tied to the controls available in your build.

## Paste this request with the guide

> Use this guide to help me operate Model Library Organizer (MLO). My version is [version from the top of the window], my interface language is [language], and my goal is [what I want to do]. Answer in my language. Name the tab and button for each step. If my screenshot or version differs from the guide, ask for the visible label before suggesting another action. Use example paths unless I provide the actual paths. For actions that move models, write TXT files, or submit generation jobs, tell me when I will review and approve the change.

## Identify the build and the task

| What the user sees | Where to begin |
| --- | --- |
| Public Windows release v1.0.0 | Use the illustrated README and the [control reference](CONTROLS.md). |
| A desktop build with the Image Generation tab and a workflow catalog | Use the Workflow Studio instructions below. Confirm labels against the screen because parts of Studio still appear in Japanese. |
| Generation Workflow / 生成ワークフロー | This is MLO's generation queue and plan editor. Use the plan-specific AI guide in that tab when authoring a plan JSON. |
| Training data → Image to Text | Creates captions or tags from images. Choose this for dataset TXT, even if Workflow Studio also offers image analysis. |

Ask for only the information needed. For a UI issue, request the version, tab, button, exact error, and expected outcome. For local ComfyUI, request the real loopback URL and installed node/model names if needed. Never invent model files, custom nodes, trigger words, ports, or successful run results. Suggest redacting private paths, tokens, personal images, and prompt contents before sharing screenshots or logs.

## Find, organize, or restore models

1. Open **Models / モデル一覧**. Choose the scan folder and the top-level destination models folder. Select **Scan all / 全件調査** and choose the layout.
2. Review the proposed files and destinations. To choose a destination manually, select one row and use **Edit destination / links**, or double-click the row. File structure, metadata, and source matches carry different amounts of evidence.
3. Run approved proposals only after checking the final confirmation. In **History / Restore**, select the corresponding move history if you need to undo a change. A scan inventory records locations. Restoration requires the associated move journal.
4. For trigger words and available previews, use **Model inspection → Preview**. Compatibility is a family estimate. Model lookup from an image requires recorded generation metadata. Source TXT is a model reference note, distinct from the caption TXT of an image.

## Create and edit captions

1. Open **Training data → Image to Text**. Select the image folder, supported adapter, and its model folder. Pick a small sample first. Configure thresholds where the selected adapter exposes them.
2. Install the Organizer custom nodes into the intended ComfyUI instance on first use or after a node update. Restart that instance. Once it is listening, check the connection using the actual local address and port.
3. For the MLO run option, use **Run in ComfyUI and save image hardlinks + TXT**. The result goes to the adapter subfolder of the image folder. The hardlinks and images must be on the same drive. Existing TXT files are skipped. To build a workflow for use in ComfyUI, use **Save ComfyUI workflow template**, then load the workflow in ComfyUI. The node ZIP contains the implementation and is installed separately.
4. Use **Edit Text** for individual captions and batch text operations. Use **Tag editor** for thumbnail browsing, tag changes, and bulk edits. Verify the selected scope, review the proposed changes, and save. A tag count shows occurrences among caption files. Use the backup/undo controls to recover eligible TXT edits.

## Workflow Studio desktop builds

### Adjust a workflow preview

1. Open **Image Generation / 画像生成** and choose a built-in comparison, **フォルダ解析 → 一括生成**, or a saved Image to Text workflow.
2. Single-click a supported node for fields inside the node. Double-click or use **設定を編集…** for the full settings. For the saved PixAI Combined workflow, **画像解析の設定** opens the model, image folder, and threshold settings. Some custom or imported nodes support inspection only.
3. Use **JSON 保存** to save an editable ComfyUI workflow. Save edited imported workflows under a new name. Use **生成計画 JSON 保存…** for a built-in MLO generation queue plan. A ComfyUI workflow graph, a ComfyUI API prompt, a caption report, and an MLO plan have different structures.
4. Ask for the intended runtime, installed checkpoint and LoRA paths, and output folder before building a generation plan. If the user wants images generated, review the plan and use **▶ 生成開始** for a supported recipe. **生成状況** shows progress and completed image timing when available.

### Analyze a folder before generating images

1. Open **フォルダ解析 → 一括生成** and choose the reference folder and caption model. Run **解析のみ実行** and review or edit the generated positive prompts.
2. In **モデルと生成条件**, select the generation checkpoint, optional LoRA, and common parameters. The caption model and generation model are separate.
3. Set the local ComfyUI address and its actual output directory in **ComfyUI 接続・保存先**. The desktop build can open the local browser UI, start a configured desktop launcher, or submit in the background. Check dependencies for the selected ComfyUI instance.
4. Save the generation plan or send it to the queue. For a small test, use a temporary output folder configured on that ComfyUI instance. The Studio can keep running generation jobs in the background.

## AI-generated plans and troubleshooting

- In **生成ワークフロー → AI用JSON作成ガイド…**, copy the dedicated plan prompt. Supply image counts, desired order, prompts, seeds, model-relative paths, local URL, and the actual output directory. Keep `repeat` off for run-once plans unless repetition is requested.
- Use **生成計画をインポート…** for a compatible MLO plan. Use ComfyUI's workflow loader for a graph JSON. Keep a completed plan and its state together when reviewing a run.
- For a missing-node error, check which ComfyUI instance is listening and whether the required node pack is available in that instance. For a save-path error, check the selected folder against the running server's output setting. For a translated screen with mixed labels, match the operation and ask for the visible button.

[English README](../README.md) · [日本語 README](../README.JP.md) · [简体中文 README](../README.ZH.md) · [Complete control reference](CONTROLS.md)
