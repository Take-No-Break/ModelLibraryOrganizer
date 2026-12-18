# Model Library Organizer — guide for AI assistants

Attach this Markdown file or paste it into your AI chat. Add your MLO version, interface language, and what you want to do. The guide keeps the assistance tied to the controls available in your build.

## Paste this request with the guide

> Use this guide to help me operate Model Library Organizer (MLO). My version is [version from the top of the window], my interface language is [language], and my goal is [what I want to do]. Answer in my language. Name the tab and button for each step. If my screenshot or version differs from the guide, ask for the visible label before suggesting another action. Use example paths unless I provide the actual paths. For actions that move models, write TXT files, or submit generation jobs, tell me when I will review and approve the change.

## Identify the build and the task

| What the user sees | Where to begin |
| --- | --- |
| Windows v1.0.48 and newer, with the Image Generation tab | Use the Workflow Studio instructions below. New installations start with an empty catalog. |
| Windows v1.0.0 | Use the illustrated README and the [control reference](CONTROLS.md) for the original features. |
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

## Workflow Studio

### Adjust a workflow preview

1. Open **Image Generation / 画像生成 → Studio settings / Studio の設定**. Set the local ComfyUI URL, its folder or custom_nodes folder, the models and output locations, and the workflow folder if you have one. Checkpoints and LoRAs can use separate folders. Use **Test connection**. Register shared model paths in ComfyUI too. [ComfyUI model-path example](https://github.com/Comfy-Org/ComfyUI/blob/master/extra_model_paths.yaml.example)
2. Use **Open JSON…** to view a ComfyUI graph or API JSON, or **Create workflow…** to start a comparison or folder analysis. Click a supported node for fields inside the preview. Double-click or use **Edit settings…** for the full settings. Imported graphs are inspected and saved as copies. API JSON is previewed and copied in its original format.
3. Open **Required nodes and models…**. It lists graph node types even before connecting, and marks registered and missing nodes after checking the local server. Known loader model names are compared against its available choices. For Organizer nodes, use **Install Organizer nodes…** in Studio settings and restart ComfyUI. Consult ComfyUI Manager or the workflow's source for other missing nodes.
4. Use **Save ComfyUI workflow JSON…** for the ComfyUI canvas, **Save MLO generation plan JSON…** for the MLO queue, and **Save analysis report JSON…** to reopen reviewed captions. Use **Start generation** after checking the plan. **Generation status** shows progress and per-image timing when available.

### Analyze a folder before generating images

1. Under **Create workflow…**, select **Folder analysis → batch generation**. Choose the image folder, caption adapter and the installed model folder. Install the Organizer nodes and the adapter's dependencies in the ComfyUI environment.
2. Run **Run image analysis**, then review or edit the generated positive prompts. The analysis report can be saved and reopened. The ComfyUI workflow JSON from this editor runs analysis. The reviewed captions are carried into the MLO generation plan.
3. Under **Models and generation settings**, select the generation checkpoint, optional LoRA, and shared parameters. Set the local URL and actual ComfyUI output folder under **ComfyUI connection and output**.
4. Save the MLO generation plan or send it to the queue. MLO can open the browser UI, launch a configured ComfyUI Desktop executable, or run in the background.

## AI-generated plans and troubleshooting

- In **生成ワークフロー → AI用JSON作成ガイド…**, copy the dedicated plan prompt. Supply image counts, desired order, prompts, seeds, model-relative paths, local URL, and the actual output directory. Keep `repeat` off for run-once plans unless repetition is requested.
- Use **生成計画をインポート…** for a compatible MLO plan. Use ComfyUI's workflow loader for a graph JSON. Keep a completed plan and its state together when reviewing a run.
- For a missing-node error, check which ComfyUI instance is listening and whether the required node pack is available in that instance. For a save-path error, check the selected folder against the running server's output setting. For a translated screen with mixed labels, match the operation and ask for the visible button.

[English README](../README.md) · [日本語 README](../README.JP.md) · [简体中文 README](../README.ZH.md) · [Complete control reference](CONTROLS.md)
