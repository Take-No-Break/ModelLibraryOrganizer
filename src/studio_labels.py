"""Workflow Studio translations. Secondary text uses English where a translation is unavailable."""
from locales import CATALOG

for row in '''ComfyUI ワークフロー JSON|ComfyUI workflow JSON|JSON de fluxo do ComfyUI
MLO 生成計画 JSON|MLO generation plan JSON|JSON de plano de geração do MLO
解析レポート JSON|Analysis report JSON|JSON do relatório de análise
構成例|Example|Exemplo
設定済み|Configured|Configurado
テンプレート|Template|Modelo
API 自動配置|API graph|Grafo da API
作成者|Creator|Autor
記載なし|Unspecified|Não informado
読み込めなかった JSON {count} 件|{count} JSON files could not be read|Não foi possível ler {count} arquivos JSON
一致するワークフローがありません|No matching workflows|Nenhum fluxo corresponde à busca
ComfyUI のワークフロー JSON または API JSON を選択してください。|Choose a ComfyUI workflow or API JSON file.|Selecione um JSON de fluxo ou de API do ComfyUI.
元のワークフローとは別の名前で保存してください。|Choose a different filename from the original workflow.|Use um nome diferente do arquivo original.
ホイールで拡大  ·  ドラッグで移動  ·  ダブルクリックで注目    ｜    紫  モデル      緑  テキスト      橙  生成      青  出力|Scroll to zoom · Drag to pan · Double-click to focus    /    Purple: models · Green: text · Orange: generation · Blue: output|Roda para ampliar · Arraste para mover · Clique duplo para focar. Roxo: modelos · Verde: texto · Laranja: geração · Azul: saída
設定を編集し、プレビューを更新できます。準備ができたら「生成開始」でキューに送ります。|Edit the settings and refresh the preview. Start generation when ready to send the plan to the queue.|Edite os ajustes e atualize a prévia. Quando estiver pronto, inicie a geração para enviar o plano à fila.
ノードの種類と数は同じです。左の A を固定中。別の項目を選ぶと右の B が切り替わります。|Both graphs have the same node types and counts. A stays pinned. Select another workflow to change B.|Os grafos têm os mesmos tipos e quantidades de nós. A fica fixo. Selecione outro fluxo para alterar B.
B で増加 {added} / B で減少 {removed}|Added in B: {added} / Removed in B: {removed}|Adicionados em B: {added} / Removidos de B: {removed}
ローカル ComfyUI の登録ノードを照合中…|Checking registered nodes in local ComfyUI…|Verificando os nós registrados no ComfyUI local…
照合が完了しました。|Check complete.|Verificação concluída.
ComfyUI に接続できません。Studio の設定で URL を確認してください。|Could not connect to ComfyUI. Check the URL in Studio settings.|Falha na conexão com o ComfyUI. Confira a URL nas configurações do Studio.
ComfyUI のノード一覧を取得できませんでした。|ComfyUI did not return a node list.|O ComfyUI não retornou uma lista de nós.
まだ生成計画を開いていません。|No generation plan has been opened.|Nenhum plano de geração foi aberto.
画像生成  ·  計画の確認と実行|Image Generation · Review and run plan|Geração de imagens · Revisar e executar plano
起動エラー|Startup error|Erro ao iniciar
{count} 枚保存|{count} images saved|{count} imagens salvas
直前の生成 {seconds:.1f} 秒/枚|Last generation: {seconds:.1f} s/image|Última geração: {seconds:.1f} s/imagem
直前の待機込み {seconds:.1f} 秒/枚|Last generation with wait: {seconds:.1f} s/image|Última geração com espera: {seconds:.1f} s/imagem
{nodes} ノード / {links} 接続|{nodes} nodes / {links} links|{nodes} nós / {links} conexões
ノードを選ぶと、接続元と接続先が表示されます。|Select a node to see its incoming and outgoing connections.|Selecione um nó para ver as conexões de entrada e saída.
拡大すると入力欄を表示|Zoom in to show inputs|Amplie para ver os campos
同じプロンプト・シード・LoRAで、チェックポイントごとの描写を比べます。|Compare checkpoints with the same prompt, seed and LoRA.|Compare checkpoints com o mesmo prompt, semente e LoRA.
ベースモデルと強度を固定し、LoRAだけを交換。比較用に未適用の1枚も加えられます。|Compare LoRAs with the same base model and strength. You can include a base image.|Compare LoRAs com o mesmo modelo base e intensidade. É possível incluir uma imagem sem LoRA.
同じ組み合わせで MODEL と CLIP の強度を段階的に変更。0 で未適用の状態を確認できます。|Vary the MODEL and CLIP strengths of one LoRA. Zero shows the base model.|Varie a intensidade de MODEL e CLIP em um LoRA. Zero mostra o modelo base.
シード・ステップ・スケジューラーを固定してサンプリング方式を比べます。|Compare samplers with the same seed, steps and scheduler.|Compare amostradores com a mesma semente, passos e agendador.
プロンプトへの追従の強さを変え、構図や色への影響を確認します。|Vary prompt guidance and compare the composition and color.|Varie o nível de orientação do prompt e compare composição e cor.
ステップ数だけを変え、細部の変化と処理時間のバランスを調べます。|Vary the step count to compare detail and generation time.|Varie o número de passos e compare detalhes e tempo de geração.
直下の画像を自然順に一括解析。結果を確認してから、1件ずつ生成キューへ渡します。|Analyze the images directly in a folder in natural order. Review the captions before queuing one generation per image.|Analise as imagens da pasta em ordem natural. Revise as legendas antes de enviar cada imagem à fila.
補助|Utility|Utilitário
比較|Comparison|Comparação
処理の内容はノードを選択して確認できます。|Select a node to inspect the workflow.|Selecione um nó para inspecionar o fluxo.
32 MB を超えています|The file exceeds 32 MB|O arquivo tem mais de 32 MB
1つのプロンプトを複数のチェックポイントに分岐。各モデルの最新・前回・前々回を表示します。|Use one prompt with multiple checkpoints and review recent outputs.|Use um prompt com vários checkpoints e revise as saídas recentes.
選択したモデルから比較用のワークフローを作成します。|Create a comparison workflow from the selected models.|Crie um fluxo de comparação com os modelos selecionados.
画像編集|Image editing|Edição de imagens
参照画像と指示文を使って衣装やディテールを編集します。|Edit image details using a reference and a prompt.|Edite detalhes da imagem com uma referência e um prompt.
参照画像の構造や輪郭を条件に加えて生成します。|Generate using the structure or outline of a reference image.|Gere uma imagem usando a estrutura ou o contorno de uma referência.
解析＋生成|Analysis and generation|Análise e geração
画像からテキストを抽出し、生成用のプロンプトとして使用します。|Extract text from images and use it as a generation prompt.|Extraia texto de imagens e use-o como prompt.
一括生成|Batch generation|Geração em lote
複数のプロンプトや生成条件をまとめて処理します。|Process multiple prompts or generation settings in a batch.|Processe vários prompts ou ajustes em lote.
画像とテキストを入力にして、画像を生成・加工します。|Generate or edit an image using an image and text as input.|Gere ou edite uma imagem usando imagem e texto como entrada.
モデル、プロンプト、サンプリング条件を使って画像を生成します。|Generate images with the configured models, prompts and sampling settings.|Gere imagens com os modelos, prompts e ajustes de amostragem definidos.
一括解析|Batch analysis|Análise em lote
複数の画像からタグや説明文を抽出します。|Extract tags or captions from multiple images.|Extraia tags ou legendas de várias imagens.
画像解析|Image analysis|Análise de imagens
参照画像を解析し、タグや説明文を確認します。|Analyze the reference image and review its tags or caption.|Analise a referência e confira suas tags ou legenda.
解析レポートの件数が一致しません。|The analysis report item count does not match.|A contagem de itens do relatório não confere.
画像フォルダの絶対パスを指定してください。|Select an absolute path to the image folder.|Selecione o caminho absoluto da pasta de imagens.
画像フォルダーの絶対パスを指定してください。|Select an absolute path to the image folder.|Selecione o caminho absoluto da pasta de imagens.
Studio の設定で画像解析モデルフォルダーを指定してください。|Set the image analysis model folder in Studio settings.|Escolha a pasta de modelos de análise nas configurações do Studio.
画像フォルダーに対象画像がありません。|The folder has no supported images.|A pasta não contém imagens compatíveis.
ComfyUI から有効な解析結果が返りませんでした。|ComfyUI did not return valid captions.|O ComfyUI não retornou legendas válidas.
ComfyUI から全画像の解析結果が返りませんでした。|ComfyUI did not return a caption for every image.|O ComfyUI não retornou uma legenda para cada imagem.
固定するチェックポイントを1つ選択してください。|Choose one fixed checkpoint.|Escolha um checkpoint fixo.
共通の LoRA は1つまでです。|Choose at most one shared LoRA.|Escolha até um LoRA compartilhado.
強度を比較する LoRA を選択してください。|Choose a LoRA for the strength comparison.|Escolha um LoRA para comparar intensidades.
幅・高さは16～16384の8の倍数で指定します。|Width and height must be multiples of 8 from 16 through 16384.|Use largura e altura múltiplas de 8 entre 16 e 16384.
シードが範囲外です。|Seed is out of range.|A semente está fora do intervalo.
サンプラーとスケジューラーを指定してください。|Choose a sampler and scheduler.|Escolha o amostrador e o agendador.
共通ポジティブを入力してください。|Enter the shared positive prompt.|Insira o prompt positivo compartilhado.
比較対象を2つ以上指定してください。|Choose at least two settings to compare.|Selecione pelo menos duas condições para comparar.
CFG は0～100、steps は1～10000、強度は−20～20で指定してください。|Use CFG 0–100, steps 1–10000 and strength −20 to 20.|Use CFG de 0 a 100, passos de 1 a 10000 e intensidade de −20 a 20.
件目の元画像名またはプロンプトが空です。|: The source name or prompt is empty.|: O nome da imagem ou o prompt está vazio.
LoRA なし|No LoRA|Sem LoRA
同じ条件が重複しています。値や LoRA 強度を確認してください。|Duplicate comparison settings. Check your values and LoRA strengths.|Há condições repetidas. Confira os valores e a intensidade do LoRA.
各条件につき 1 枚。比較では同一シードを使います。|One image per setting, with the same seed for comparison.|Uma imagem por condição, com a mesma semente.
フォルダ直下の全画像を解析し、確認後にキューを作成します。|Analyze images directly in the folder and review results before creating the queue.|Analise as imagens da pasta e revise os resultados antes de criar a fila.
変更する値  ·  カンマ区切り|Values to compare · comma-separated|Valores para comparar · separados por vírgula
複数|Multiple|Vários
固定|Fixed|Fixo
LoRA なしの基準画像を先頭に加える|Include a base image without LoRA|Incluir uma imagem base sem LoRA
＋ 共通ポジティブ|+ Shared positive prompt|+ Prompt positivo compartilhado
− 共通ネガティブ|− Shared negative prompt|− Prompt negativo compartilhado
ポジティブは解析結果から自動設定。先頭シードから1件ずつ加算します。|Captions become the positive prompts. The seed increments for each image.|As legendas viram prompts positivos. A semente aumenta a cada imagem.
共通設定  ·  LoRA 欄が空ならベースモデルのみ|Shared settings · leave LoRA empty to use the base model|Ajustes compartilhados · deixe LoRA vazio para usar o modelo base
MODEL 強度|MODEL strength|Intensidade de MODEL
CLIP 強度|CLIP strength|Intensidade de CLIP
ローカルの ComfyUI が停止中なら、登録したランチャーで起動します。デスクトップを表示する場合は ComfyUI Desktop の EXE を選択します。|If ComfyUI is stopped, MLO can open the selected launcher. Choose the ComfyUI Desktop executable to open Desktop.|Se o ComfyUI estiver parado, o MLO pode abrir o inicializador escolhido. Para abrir o Desktop, escolha seu executável.
現在の ComfyUI が使用する出力先を指定します。各計画の繰り返しは初期状態でオフです。|Select the output folder this ComfyUI instance uses. Plans run once by default.|Selecione a pasta de saída desta instância do ComfyUI. Por padrão, o plano é executado uma vez.
比較時にトリガーワードは自動追加しません。対象モデルの互換性はご自身で確認してください。|Include any trigger words in your prompt and check your model compatibility.|Inclua palavras de ativação no prompt e confira a compatibilidade dos modelos.
ComfyUI Desktop の EXE を指定してください。|Select the ComfyUI Desktop executable.|Selecione o executável do ComfyUI Desktop.
ComfyUIの起動待ちを停止しました。|Stopped waiting for ComfyUI to start.|A espera pela inicialização do ComfyUI foi interrompida.
ComfyUI Desktopの接続先URLを確認してください。|Check the ComfyUI Desktop URL.|Confira a URL do ComfyUI Desktop.
Studio の設定でチェックポイントまたは LoRA のフォルダーを指定してください。|Choose the checkpoint and LoRA folders in Studio settings.|Escolha as pastas de checkpoints e LoRA nas configurações do Studio.
チェックポイント {checkpoints} 件 / LoRA {loras} 件。プロンプトとシードは全条件で共通です。|{checkpoints} checkpoints / {loras} LoRAs. All comparisons share the prompt and seed.|{checkpoints} checkpoints / {loras} LoRAs. Todas as comparações usam o mesmo prompt e semente.
選択行のポジティブ  ·  編集は行の切り替え時と計画作成時に反映|Selected positive prompt. Edits are applied when you change rows or create a plan.|Prompt positivo selecionado. As edições são aplicadas ao trocar de linha ou criar um plano.
再解析するか、保存済みレポートを読み込んでください。|Analyze the images again or open a saved report.|Analise novamente ou abra um relatório salvo.
{count} 件を解析しました。次に「モデルと生成条件」を設定してください。|Analyzed {count} images. Set the models and generation settings next.|{count} imagens analisadas. Agora configure os modelos e a geração.
解析結果を待機中です。|Waiting for the analysis.|Aguardando a análise.
解析中  ·  全画像の解析が終わるまで生成は開始しません。|Analyzing images. Generation starts after analysis and review.|Analisando imagens. A geração começa após a análise e a revisão.
入力先が変わったため解析結果を破棄しました。|The inputs changed. The old analysis result was discarded.|As entradas mudaram. O resultado anterior foi descartado.
解析を終了しました。|Analysis ended.|Análise encerrada.
例  896 × 896|Example: 896 × 896|Exemplo: 896 × 896
ComfyUI 版はフォルダを再解析します。編集を反映するには MLO のキューを使ってください。|ComfyUI reanalyzes the folder. Use the MLO queue to preserve edited captions.|O ComfyUI refaz a análise. Para preservar as legendas editadas, use a fila do MLO.
ComfyUI の出力フォルダを指定してください。|Select the ComfyUI output folder.|Selecione a pasta de saída do ComfyUI.
生成計画を保存するには、画像を解析してプロンプトを確認してください。|Analyze the images and review prompts before saving a generation plan.|Analise as imagens e revise os prompts antes de salvar o plano.
この計画には実行履歴があります。別名で保存してください。|This plan already has a run history. Save it under a new name.|Este plano tem histórico de execução. Salve com outro nome.
生成計画を保存しました。|Generation plan saved.|Plano de geração salvo.
ComfyUI 接続待ち。{count} 枚の計画を保存しました。|Waiting for ComfyUI. Saved a plan for {count} images.|Aguardando o ComfyUI. O plano de {count} imagens foi salvo.
生成キューを開始しました。{count} 枚。|Started the generation queue for {count} images.|Fila de geração iniciada para {count} imagens.
生成を開始できませんでした。|Could not start generation.|Não foi possível iniciar a geração.
{label} の有効な絶対パスを選択してください。|Choose a valid absolute path for {label}.|Escolha um caminho absoluto válido para {label}.
接続を確認中…|Testing connection…|Testando conexão…
ComfyUI のサーバーを確認できませんでした。|Could not verify the ComfyUI server.|Não foi possível verificar o servidor do ComfyUI.
ComfyUI に接続できました。|Connected to ComfyUI.|Conectado ao ComfyUI.
先に使用中の ComfyUI または custom_nodes のフォルダーを指定してください。|Choose the ComfyUI folder or its custom_nodes folder first.|Primeiro escolha a pasta do ComfyUI ou a pasta custom_nodes.
選んだ ComfyUI の custom_nodes に Organizer ノードを導入しますか？|Install Organizer nodes into the selected ComfyUI custom_nodes folder?|Instalar os nós do Organizer na pasta custom_nodes selecionada?
ノードを導入しました。ComfyUI を再起動し、必要な Python ライブラリを ComfyUI の環境に入れてください。|Nodes installed. Restart ComfyUI and install any required Python libraries in its environment.|Nós instalados. Reinicie o ComfyUI e instale as bibliotecas Python necessárias no ambiente dele.
共通 ＋ ポジティブ|Shared positive prompt|Prompt positivo compartilhado
共通 − ネガティブ|Shared negative prompt|Prompt negativo compartilhado
共通サイズ|Shared size|Tamanho compartilhado
共通プロンプト・サイズ|Shared prompts and size|Prompts e tamanho compartilhados
同条件で生成|Generate with the same settings|Gerar com as mesmas condições
内蔵 VAE|Built-in VAE|VAE integrado
＋ 共通|Shared positive|Positivo compartilhado
− 共通|Shared negative|Negativo compartilhado
生成キュー|Generation queue|Fila de geração
生成状況|Generation status|Status da geração
全体表示|Fit graph|Ajustar grafo
追加…|Add…|Adicionar…
外す|Remove|Remover
読み込む|Open|Abrir
画像フォルダ|Image folder|Pasta de imagens
画像フォルダー|Image folder|Pasta de imagens
モデルフォルダー|Model folder|Pasta do modelo
保存フォルダー|Save folder|Pasta de destino
保存サブフォルダー|Output subfolder|Subpasta de saída
解析モデル|Analysis model|Modelo de análise
デバイス|Device|Dispositivo
一般|General|Geral
キャラクター|Character|Personagem
スタイル|Style|Estilo
作品|Copyright|Obra
メタ|Meta|Meta
レーティング|Rating|Classificação
CL Tagger 閾値|CL Tagger threshold|Limite do CL Tagger
Taggerine 閾値|Taggerine threshold|Limite do Taggerine
JoyCaption 指示|JoyCaption instruction|Instrução de JoyCaption
最大トークン数|Maximum tokens|Máximo de tokens
TXT を保存|Save TXT|Salvar TXT
オン|On|Ativado
オフ|Off|Desativado
未指定|None selected|Não selecionado
元画像|Source image|Imagem de origem
入力|Inputs|Entradas
出力|Outputs|Saídas'''.splitlines():
    key, english, portuguese = row.split('|')
    CATALOG['en'][key] = english
    CATALOG['pt-BR'][key] = portuguese

for row in '''検索|Search|Pesquisar|搜索|搜尋|Buscar|Suchen|ค้นหา
更新|Refresh|Atualizar|刷新|重新整理|Actualizar|Aktualisieren|รีเฟรช
生成キュー|Generation queue|Fila de geração|生成队列|生成佇列|Cola de generación|Erzeugungswarteschlange|คิวการสร้าง
生成状況|Generation status|Status da geração|生成状态|生成狀態|Estado de generación|Erzeugungsstatus|สถานะการสร้าง
全体表示|Fit graph|Ajustar grafo|适应画布|符合畫布|Ajustar grafo|Graph einpassen|พอดีกับผืนงาน
追加…|Add…|Adicionar…|添加…|新增…|Añadir…|Hinzufügen…|เพิ่ม…
外す|Remove|Remover|移除|移除|Quitar|Entfernen|นำออก
画像フォルダ|Image folder|Pasta de imagens|图像文件夹|影像資料夾|Carpeta de imágenes|Bildordner|โฟลเดอร์ภาพ
画像フォルダー|Image folder|Pasta de imagens|图像文件夹|影像資料夾|Carpeta de imágenes|Bildordner|โฟลเดอร์ภาพ
解像度|Resolution|Resolução|分辨率|解析度|Resolución|Auflösung|ความละเอียด
元画像|Source image|Imagem de origem|源图像|來源影像|Imagen original|Quellbild|ภาพต้นฉบับ
出力|Outputs|Saídas|输出|輸出|Salidas|Ausgänge|เอาต์พุต
入力|Inputs|Entradas|输入|輸入|Entradas|Eingänge|อินพุต
準備中|Preparing|Preparando|准备中|準備中|Preparando|Wird vorbereitet|กำลังเตรียม
待機中|Waiting|Aguardando|等待中|等待中|En espera|Wartet|กำลังรอ
停止待ち|Waiting to stop|Aguardando parada|等待停止|等待停止|Esperando la detención|Wartet auf Stopp|กำลังรอให้หยุด
生成中|Generating|Gerando|生成中|生成中|Generando|Wird erzeugt|กำลังสร้าง
起動エラー|Startup error|Erro ao iniciar|启动错误|啟動錯誤|Error de inicio|Startfehler|ข้อผิดพลาดตอนเริ่ม
照合が完了しました。|Check complete.|Verificação concluída.|检查完成。|檢查完成。|Comprobación completada.|Prüfung abgeschlossen.|ตรวจสอบเสร็จแล้ว
画像生成|Image Generation|Geração de imagens|图像生成|影像生成|Generación de imágenes|Bilderzeugung|สร้างภาพ
ワークフロー|Workflows|Fluxos de trabalho|工作流|工作流程|Flujos de trabajo|Workflows|เวิร์กโฟลว์
Studio の設定|Studio settings|Configurações do Studio|工作室设置|工作室設定|Ajustes de Studio|Studio-Einstellungen|ตั้งค่า Studio
ワークフローを作成…|Create workflow…|Criar fluxo…|创建工作流…|建立工作流程…|Crear flujo…|Workflow erstellen…|สร้างเวิร์กโฟลว์…
JSON を開く…|Open JSON…|Abrir JSON…|打开 JSON…|開啟 JSON…|Abrir JSON…|JSON öffnen…|เปิด JSON…
必要なノードとモデル…|Required nodes and models…|Nós e modelos necessários…|所需节点和模型…|所需節點與模型…|Nodos y modelos necesarios…|Benötigte Nodes und Modelle…|โหนดและโมเดลที่ต้องใช้…
ComfyUI ワークフロー JSON を保存…|Save ComfyUI workflow JSON…|Salvar JSON de fluxo do ComfyUI…|保存 ComfyUI 工作流 JSON…|儲存 ComfyUI 工作流程 JSON…|Guardar JSON de flujo de ComfyUI…|ComfyUI-Workflow-JSON speichern…|บันทึก JSON เวิร์กโฟลว์ ComfyUI…
ComfyUI ワークフロー JSON を別名で保存…|Save a copy of the ComfyUI workflow JSON…|Salvar cópia do JSON de fluxo do ComfyUI…|另存 ComfyUI 工作流 JSON…|另存 ComfyUI 工作流程 JSON…|Guardar copia del JSON de flujo de ComfyUI…|Kopie der ComfyUI-Workflow-JSON speichern…|บันทึกสำเนา JSON เวิร์กโฟลว์ ComfyUI…
ComfyUI API JSON のコピーを保存…|Save a copy of ComfyUI API JSON…|Salvar cópia do JSON da API do ComfyUI…|另存 ComfyUI API JSON…|另存 ComfyUI API JSON…|Guardar copia de JSON de API de ComfyUI…|Kopie der ComfyUI-API-JSON speichern…|บันทึกสำเนา ComfyUI API JSON…
MLO 生成計画 JSON を保存…|Save MLO generation plan JSON…|Salvar JSON de plano de geração do MLO…|保存 MLO 生成计划 JSON…|儲存 MLO 生成計畫 JSON…|Guardar JSON del plan de generación de MLO…|MLO-Generierungsplan als JSON speichern…|บันทึก JSON แผนการสร้างของ MLO…
生成計画 JSON を開く…|Open MLO generation plan JSON…|Abrir JSON de plano de geração do MLO…|打开 MLO 生成计划 JSON…|開啟 MLO 生成計畫 JSON…|Abrir JSON del plan de generación de MLO…|MLO-Generierungsplan-JSON öffnen…|เปิด JSON แผนการสร้างของ MLO…
解析レポート JSON を開く…|Open analysis report JSON…|Abrir JSON do relatório de análise…|打开分析报告 JSON…|開啟分析報告 JSON…|Abrir JSON del informe de análisis…|Analysebericht-JSON öffnen…|เปิด JSON รายงานการวิเคราะห์…
解析レポート JSON を保存…|Save analysis report JSON…|Salvar JSON do relatório de análise…|保存分析报告 JSON…|儲存分析報告 JSON…|Guardar JSON del informe de análisis…|Analysebericht als JSON speichern…|บันทึก JSON รายงานการวิเคราะห์…
解析用 ComfyUI ワークフロー JSON を保存…|Save ComfyUI analysis workflow JSON…|Salvar JSON de análise do ComfyUI…|保存 ComfyUI 分析工作流 JSON…|儲存 ComfyUI 分析工作流程 JSON…|Guardar JSON de flujo de análisis de ComfyUI…|ComfyUI-Analyseworkflow als JSON speichern…|บันทึก JSON เวิร์กโฟลว์วิเคราะห์ของ ComfyUI…
ワークフローはまだありません。|No workflows yet.|Ainda não há fluxos.|暂无工作流。|尚無工作流程。|Aún no hay flujos.|Noch keine Workflows.|ยังไม่มีเวิร์กโฟลว์
Studio の設定でフォルダーを指定するか、ComfyUI の JSON を開いてください。|Choose a folder in Studio settings or open a ComfyUI JSON file.|Escolha uma pasta nas configurações do Studio ou abra um JSON do ComfyUI.|在工作室设置中选择文件夹，或打开 ComfyUI JSON 文件。|在工作室設定中選擇資料夾，或開啟 ComfyUI JSON 檔。|Elige una carpeta en los ajustes de Studio o abre un JSON de ComfyUI.|Wähle einen Ordner in den Studio-Einstellungen oder öffne eine ComfyUI-JSON-Datei.|เลือกโฟลเดอร์ในการตั้งค่า Studio หรือเปิดไฟล์ ComfyUI JSON
ComfyUI のフォルダー|ComfyUI folder|Pasta do ComfyUI|ComfyUI 文件夹|ComfyUI 資料夾|Carpeta de ComfyUI|ComfyUI-Ordner|โฟลเดอร์ ComfyUI
ワークフロー JSON のフォルダー|Workflow JSON folder|Pasta dos JSON de fluxo|工作流 JSON 文件夹|工作流程 JSON 資料夾|Carpeta de JSON de flujos|Ordner für Workflow-JSON|โฟลเดอร์ JSON เวิร์กโฟลว์
ComfyUI の models フォルダー|ComfyUI models folder|Pasta models do ComfyUI|ComfyUI models 文件夹|ComfyUI models 資料夾|Carpeta models de ComfyUI|ComfyUI-Modellordner|โฟลเดอร์ models ของ ComfyUI
チェックポイントのフォルダー|Checkpoint folder|Pasta de checkpoints|检查点文件夹|檢查點資料夾|Carpeta de checkpoints|Checkpoint-Ordner|โฟลเดอร์เช็กพอยต์
LoRA のフォルダー|LoRA folder|Pasta de LoRAs|LoRA 文件夹|LoRA 資料夾|Carpeta de LoRA|LoRA-Ordner|โฟลเดอร์ LoRA
画像解析モデルのフォルダー|Image analysis model folder|Pasta de modelos de análise de imagem|图像分析模型文件夹|影像分析模型資料夾|Carpeta de modelos de análisis de imágenes|Modellordner für Bildanalyse|โฟลเดอร์โมเดลวิเคราะห์ภาพ
ComfyUI の出力フォルダ|ComfyUI output folder|Pasta de saída do ComfyUI|ComfyUI 输出文件夹|ComfyUI 輸出資料夾|Carpeta de salida de ComfyUI|ComfyUI-Ausgabeordner|โฟลเดอร์ผลลัพธ์ของ ComfyUI
ComfyUI ランチャー|ComfyUI launcher|Inicializador do ComfyUI|ComfyUI 启动程序|ComfyUI 啟動程式|Iniciador de ComfyUI|ComfyUI-Starter|ตัวเปิด ComfyUI
ローカル URL|Local URL|URL local|本地网址|本機網址|URL local|Lokale URL|URL ในเครื่อง
接続確認|Test connection|Testar conexão|测试连接|測試連線|Probar conexión|Verbindung prüfen|ทดสอบการเชื่อมต่อ
Organizer ノードを導入…|Install Organizer nodes…|Instalar nós do Organizer…|安装 Organizer 节点…|安裝 Organizer 節點…|Instalar nodos de Organizer…|Organizer-Nodes installieren…|ติดตั้งโหนด Organizer…
未照合|Unchecked|Não verificado|未检查|未檢查|Sin comprobar|Ungeprüft|ยังไม่ตรวจสอบ
未登録|Missing|Ausente|未注册|未註冊|Falta|Fehlt|ไม่พบ
登録済み|Registered|Registrado|已注册|已註冊|Registrado|Registriert|ลงทะเบียนแล้ว
画面専用ノード（ComfyUI の画面で確認）|Canvas-only nodes (check in ComfyUI)|Nós da interface (verifique no ComfyUI)|画布专用节点（在 ComfyUI 中检查）|畫布專用節點（在 ComfyUI 中檢查）|Nodos del lienzo (ver en ComfyUI)|Canvas-Nodes (in ComfyUI prüfen)|โหนดเฉพาะผืนงาน (ตรวจใน ComfyUI)
未登録の処理ノード|Missing processing nodes|Nós de processamento ausentes|缺少处理节点|缺少處理節點|Faltan nodos de procesamiento|Fehlende Verarbeitungs-Nodes|ไม่พบโหนดประมวลผล
ComfyUI の一覧にないモデル|Models absent from ComfyUI's list|Modelos ausentes da lista do ComfyUI|ComfyUI 未列出的模型|ComfyUI 未列出的模型|Modelos ausentes en ComfyUI|Modelle fehlen in der ComfyUI-Liste|ไม่พบโมเดลในรายการ ComfyUI
必要な処理ノード ({count})|Required processing nodes ({count})|Nós de processamento necessários ({count})|所需处理节点（{count}）|所需處理節點（{count}）|Nodos de procesamiento necesarios ({count})|Benötigte Verarbeitungs-Nodes ({count})|โหนดประมวลผลที่ต้องใช้ ({count})
チェックポイント比較|Checkpoint comparison|Comparação de checkpoints|检查点对比|檢查點比較|Comparación de checkpoints|Checkpoint-Vergleich|เปรียบเทียบเช็กพอยต์
LoRA 比較|LoRA comparison|Comparação de LoRAs|LoRA 对比|LoRA 比較|Comparación de LoRA|LoRA-Vergleich|เปรียบเทียบ LoRA
LoRA 強度比較|LoRA strength comparison|Comparação de intensidade de LoRA|LoRA 强度对比|LoRA 強度比較|Comparación de intensidad de LoRA|LoRA-Stärken vergleichen|เปรียบเทียบความแรง LoRA
サンプラー比較|Sampler comparison|Comparação de amostradores|采样器对比|取樣器比較|Comparación de muestreadores|Sampler-Vergleich|เปรียบเทียบตัวสุ่มตัวอย่าง
CFG 比較|CFG comparison|Comparação de CFG|CFG 对比|CFG 比較|Comparación de CFG|CFG-Vergleich|เปรียบเทียบ CFG
ステップ数比較|Step count comparison|Comparação do número de passos|步数对比|步數比較|Comparación de pasos|Schrittzahl vergleichen|เปรียบเทียบจำนวนขั้น
フォルダ解析 → 一括生成|Folder analysis → batch generation|Analisar pasta → gerar em lote|分析文件夹 → 批量生成|分析資料夾 → 批次生成|Analizar carpeta → generar en lote|Ordneranalyse → Stapelerzeugung|วิเคราะห์โฟลเดอร์ → สร้างเป็นชุด
解析・生成の設定|Analysis and generation settings|Configurar análise e geração|分析与生成设置|分析與生成設定|Ajustes de análisis y generación|Analyse und Erzeugung einstellen|ตั้งค่าการวิเคราะห์และสร้าง
比較条件を設定|Comparison settings|Configurar comparação|比较设置|比較設定|Ajustes de comparación|Vergleichseinstellungen|ตั้งค่าการเปรียบเทียบ
画像解析の設定|Image analysis settings|Configurar análise de imagens|图像分析设置|影像分析設定|Ajustes de análisis de imágenes|Bildanalyse-Einstellungen|ตั้งค่าวิเคราะห์ภาพ
保存場所を開く|Open file location|Abrir local do arquivo|打开文件位置|開啟檔案位置|Abrir ubicación del archivo|Dateispeicherort öffnen|เปิดตำแหน่งไฟล์
設定を編集…|Edit settings…|Editar configurações…|编辑设置…|編輯設定…|Editar ajustes…|Einstellungen bearbeiten…|แก้ไขการตั้งค่า…
▶ 生成開始|▶ Start generation|▶ Iniciar geração|▶ 开始生成|▶ 開始生成|▶ Iniciar generación|▶ Erzeugung starten|▶ เริ่มสร้าง
クリックで編集|Click to edit|Clique para editar|点击编辑|點擊編輯|Haz clic para editar|Zum Bearbeiten klicken|คลิกเพื่อแก้ไข
すべての設定…|All settings…|Todas as configurações…|所有设置…|所有設定…|Todos los ajustes…|Alle Einstellungen…|การตั้งค่าทั้งหมด…
生成状況…|Generation status…|Status da geração…|生成状态…|生成狀態…|Estado de generación…|Erzeugungsstatus…|สถานะการสร้าง…
モデルと生成条件|Models and generation settings|Modelos e configurações de geração|模型与生成条件|模型與生成條件|Modelos y ajustes de generación|Modelle und Erzeugungseinstellungen|โมเดลและการตั้งค่าการสร้าง
ComfyUI 接続・保存先|ComfyUI connection and output|Conexão e saída do ComfyUI|ComfyUI 连接与输出|ComfyUI 連線與輸出|Conexión y salida de ComfyUI|ComfyUI-Verbindung und Ausgabe|การเชื่อมต่อและผลลัพธ์ ComfyUI
① 画像解析・確認|① Analyze and review images|① Analisar e revisar imagens|① 分析并检查图像|① 分析並檢查影像|① Analizar y revisar imágenes|① Bilder analysieren und prüfen|① วิเคราะห์และตรวจภาพ
解析のみ実行|Run image analysis|Analisar imagens|运行图像分析|執行影像分析|Analizar imágenes|Bildanalyse starten|เริ่มวิเคราะห์ภาพ
待機停止|Stop waiting|Parar de aguardar|停止等待|停止等待|Dejar de esperar|Warten beenden|หยุดรอ
配線をプレビュー|Preview connections|Visualizar conexões|预览连接|預覽連線|Vista previa de conexiones|Verbindungen ansehen|ดูการเชื่อมต่อ
計画を作成 → キューで確認|Create plan → review queue|Criar plano → revisar fila|创建计划 → 检查队列|建立計畫 → 檢查佇列|Crear plan → revisar cola|Plan erstellen → Warteschlange prüfen|สร้างแผน → ตรวจคิว
開始時の表示|When generation starts|Ao iniciar a geração|开始生成时的操作|開始生成時的動作|Al iniciar la generación|Beim Start der Erzeugung|เมื่อเริ่มสร้าง
ブラウザーを開く|Open browser|Abrir navegador|打开浏览器|開啟瀏覽器|Abrir navegador|Browser öffnen|เปิดเบราว์เซอร์
デスクトップを起動|Launch ComfyUI Desktop|Abrir ComfyUI Desktop|启动 ComfyUI Desktop|啟動 ComfyUI Desktop|Iniciar ComfyUI Desktop|ComfyUI Desktop starten|เปิด ComfyUI Desktop
バックグラウンド|Run in background|Executar em segundo plano|后台运行|背景執行|Ejecutar en segundo plano|Im Hintergrund ausführen|ทำงานเบื้องหลัง
左右で比較|Compare side by side|Comparar lado a lado|并排比较|並排比較|Comparar en paralelo|Nebeneinander vergleichen|เปรียบเทียบแบบคู่
比較を終了|End comparison|Encerrar comparação|结束比较|結束比較|Terminar comparación|Vergleich beenden|จบการเปรียบเทียบ
作成中|Drafts|Rascunhos|草稿|草稿|Borradores|Entwürfe|ฉบับร่าง
保存済みワークフロー {count} 件|{count} saved workflows|{count} fluxos salvos|已保存 {count} 个工作流|已儲存 {count} 個工作流程|{count} flujos guardados|{count} gespeicherte Workflows|เวิร์กโฟลว์ที่บันทึก {count} รายการ
解析モデル|Analysis model|Modelo de análise|分析模型|分析模型|Modelo de análisis|Analysemodell|โมเดลวิเคราะห์
生成キューは空です。|The generation queue is empty.|A fila de geração está vazia.|生成队列为空。|生成佇列為空。|La cola de generación está vacía.|Die Erzeugungswarteschlange ist leer.|คิวการสร้างว่าง
共有 models を使う場合は ComfyUI 側にも登録してください。空欄のチェックポイント・LoRA・出力先は、既存の標準サブフォルダーから選びます。|Register shared model folders in ComfyUI too. Blank model and output fields use existing standard subfolders when available.|Cadastre também as pastas compartilhadas no ComfyUI. Campos de modelo e saída vazios usam as subpastas padrão existentes.|共享模型文件夹也需要在 ComfyUI 中注册。模型与输出路径留空时，会使用已有的标准子文件夹。|共用模型資料夾也需在 ComfyUI 中註冊。模型與輸出路徑留空時會使用現有的標準子資料夾。|Registra también las carpetas compartidas en ComfyUI. Los campos vacíos usan las subcarpetas estándar existentes.|Registriere gemeinsame Modellordner auch in ComfyUI. Leere Modell- und Ausgabefelder verwenden vorhandene Standardunterordner.|ลงทะเบียนโฟลเดอร์โมเดลที่ใช้ร่วมกันใน ComfyUI ด้วย ช่องที่เว้นว่างจะใช้โฟลเดอร์ย่อยมาตรฐานที่มีอยู่
Studio の設定から Organizer ノードを導入し、ComfyUI を再起動してください。|Install Organizer nodes from Studio settings, then restart ComfyUI.|Instale os nós do Organizer nas configurações do Studio e reinicie o ComfyUI.|在工作室设置中安装 Organizer 节点，然后重启 ComfyUI。|在工作室設定中安裝 Organizer 節點，再重新啟動 ComfyUI。|Instala los nodos de Organizer desde los ajustes de Studio y reinicia ComfyUI.|Installiere die Organizer-Nodes in den Studio-Einstellungen und starte ComfyUI neu.|ติดตั้งโหนด Organizer จากการตั้งค่า Studio แล้วเริ่ม ComfyUI ใหม่
その他の未登録ノードは、ComfyUI Manager の不足ノード一覧や配布元で確認してください。|For other missing nodes, check ComfyUI Manager or the workflow's source.|Para outros nós ausentes, consulte o ComfyUI Manager ou a fonte do fluxo.|其他缺少的节点请在 ComfyUI Manager 或工作流来源中查看。|其他缺少的節點請在 ComfyUI Manager 或工作流程來源中查看。|Para otros nodos, consulta ComfyUI Manager o la fuente del flujo.|Prüfe für andere fehlende Nodes den ComfyUI Manager oder die Quelle des Workflows.|สำหรับโหนดอื่นที่ขาด ให้ตรวจ ComfyUI Manager หรือแหล่งที่มาของเวิร์กโฟลว์
標準フォルダーを入力|Fill in standard folders|Preencher pastas padrão|填入标准文件夹|填入標準資料夾|Rellenar carpetas estándar|Standardordner eintragen|กรอกโฟลเดอร์มาตรฐาน
見つかった標準フォルダーを入力しました。保存前に確認してください。|Filled the available standard folders. Review them before saving.|Pastas padrão preenchidas. Revise antes de salvar.|已填入找到的标准文件夹，请在保存前检查。|已填入找到的標準資料夾，請在儲存前檢查。|Se han rellenado las carpetas estándar. Revísalas antes de guardar.|Vorhandene Standardordner wurden eingetragen. Prüfe sie vor dem Speichern.|กรอกโฟลเดอร์มาตรฐานที่พบแล้ว ตรวจสอบก่อนบันทึก
1. Studio の設定で ComfyUI の URL とフォルダーを設定します。|1. Set the ComfyUI URL and folders in Studio settings.|1. Defina a URL do ComfyUI e as pastas nas configurações do Studio.|1. 在工作室设置中填写 ComfyUI 网址和文件夹。|1. 在工作室設定中填寫 ComfyUI 網址和資料夾。|1. Configura la URL y las carpetas de ComfyUI en los ajustes de Studio.|1. Stelle ComfyUI-URL und Ordner in den Studio-Einstellungen ein.|1. ตั้งค่า URL ของ ComfyUI และโฟลเดอร์ใน Studio
2. ComfyUI の JSON を開くか、ワークフローを作成します。|2. Open a ComfyUI JSON or create a workflow.|2. Abra um JSON do ComfyUI ou crie um fluxo.|2. 打开 ComfyUI JSON 或创建工作流。|2. 開啟 ComfyUI JSON 或建立工作流程。|2. Abre un JSON de ComfyUI o crea un flujo.|2. Öffne ein ComfyUI-JSON oder erstelle einen Workflow.|2. เปิด ComfyUI JSON หรือสร้างเวิร์กโฟลว์
3. 必要なノードとモデルを接続先の ComfyUI で照合します。|3. Check the required nodes and models against the connected ComfyUI.|3. Confira os nós e modelos em relação ao ComfyUI conectado.|3. 对照已连接的 ComfyUI 检查所需节点和模型。|3. 對照已連線的 ComfyUI 檢查所需節點與模型。|3. Comprueba los nodos y modelos requeridos en ComfyUI.|3. Prüfe benötigte Nodes und Modelle im verbundenen ComfyUI.|3. ตรวจโหนดและโมเดลที่ต้องใช้กับ ComfyUI ที่เชื่อมต่อ
4. JSON を保存する際は、ComfyUI 用か MLO 用かをボタン名で確認します。|4. When saving JSON, choose the button for ComfyUI or for MLO.|4. Ao salvar JSON, escolha o botão do ComfyUI ou do MLO.|4. 保存 JSON 时，根据按钮名称选择 ComfyUI 或 MLO 用途。|4. 儲存 JSON 時，依按鈕名稱選擇 ComfyUI 或 MLO 用途。|4. Al guardar JSON, elige el botón de ComfyUI o el de MLO.|4. Wähle beim Speichern die Schaltfläche für ComfyUI oder MLO.|4. เมื่อบันทึก JSON ให้เลือกปุ่มสำหรับ ComfyUI หรือ MLO'''.splitlines():
    key, *labels = row.split('|')
    for code, text in zip(('en', 'pt-BR', 'zh-CN', 'zh-TW', 'es', 'de', 'th'), labels):
        CATALOG[code][key] = text
