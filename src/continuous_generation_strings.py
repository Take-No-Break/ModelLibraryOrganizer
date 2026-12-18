from locales import CATALOG


LABELS = """連続生成キュー|Continuous generation queue|Cola de generación continua|连续生成队列|連續生成佇列|คิวการสร้างภาพต่อเนื่อง|Warteschlange für Seriengenerierung|Fila de geração contínua
連続生成キュー…|Continuous generation queue…|Cola de generación continua…|连续生成队列…|連續生成佇列…|คิวการสร้างภาพต่อเนื่อง…|Warteschlange für Seriengenerierung…|Fila de geração contínua…
ComfyUIの画像出力先|ComfyUI image output folder|Carpeta de salida de ComfyUI|ComfyUI 图像输出目录|ComfyUI 圖片輸出資料夾|โฟลเดอร์ภาพขาออกของ ComfyUI|ComfyUI-Ausgabeordner|Pasta de saída de imagens do ComfyUI
最後の設定の後に先頭へ戻って繰り返す|Repeat from the first job after the last|Volver al primer trabajo al terminar|完成最后一项后从头循环|完成最後一項後從頭循環|วนกลับไปงานแรกหลังจบงานสุดท้าย|Nach dem letzten Auftrag von vorn beginnen|Voltar ao primeiro trabalho após o último
実行する設定|Job|Trabajo|任务|工作|งาน|Auftrag|Trabalho
チェックポイント|Checkpoint|Checkpoint|检查点|檢查點|เช็กพอยต์|Checkpoint|Checkpoint
枚数|Images|Imágenes|图片数量|圖片數量|จำนวนภาพ|Bilder|Imagens
比較設定から追加|Add comparison selection|Añadir selección de comparación|添加已选对比设置|新增已選的比較設定|เพิ่มรายการที่เลือกในหน้าการเปรียบเทียบ|Vergleichsauswahl hinzufügen|Adicionar seleção de comparação
設定を追加…|Add job…|Añadir trabajo…|添加任务…|新增工作…|เพิ่มงาน…|Auftrag hinzufügen…|Adicionar trabalho…
編集…|Edit…|Editar…|编辑…|編輯…|แก้ไข…|Bearbeiten…|Editar…
上へ|Move up|Subir|上移|上移|เลื่อนขึ้น|Nach oben|Mover para cima
下へ|Move down|Bajar|下移|下移|เลื่อนลง|Nach unten|Mover para baixo
削除|Remove|Eliminar|移除|移除|นำออก|Entfernen|Remover
計画を開く…|Open plan…|Abrir plan…|打开计划…|開啟計畫…|เปิดแผน…|Plan öffnen…|Abrir plano…
保存|Save|Guardar|保存|儲存|บันทึก|Speichern|Salvar
別名で保存…|Save as…|Guardar como…|另存为…|另存新檔…|บันทึกเป็น…|Speichern unter…|Salvar como…
場所を開く|Open folder|Abrir carpeta|打开文件夹|開啟資料夾|เปิดโฟลเดอร์|Ordner öffnen|Abrir pasta
開始／再開|Start / Resume|Iniciar / Reanudar|开始／继续|開始／繼續|เริ่ม / ทำต่อ|Starten / Fortsetzen|Iniciar / Retomar
今の1枚で停止|Stop after current image|Detener tras la imagen actual|完成当前图片后停止|完成目前圖片後停止|หยุดหลังภาพปัจจุบัน|Nach aktuellem Bild anhalten|Parar após a imagem atual
生成計画|Generation plan|Plan de generación|生成计划|生成計畫|แผนการสร้างภาพ|Generierungsplan|Plano de geração
生成設定|Generation job|Trabajo de generación|生成任务|生成工作|งานสร้างภาพ|Generierungsauftrag|Trabalho de geração
設定の名前|Job name|Nombre del trabajo|任务名称|工作名稱|ชื่องาน|Auftragsname|Nome do trabalho
先頭に入れるトリガー|Trigger words at the start|Palabras de activación al inicio|开头的触发词|開頭的觸發詞|คำกระตุ้นที่ต้นพรอมต์|Triggerwörter am Anfang|Palavras de ativação no início
シード|Seed|Semilla|种子|種子|ซีด|Startwert|Semente
幅|Width|Ancho|宽度|寬度|ความกว้าง|Breite|Largura
高さ|Height|Altura|高度|高度|ความสูง|Höhe|Altura
ステップ|Steps|Pasos|步数|步數|จำนวนขั้น|Schritte|Passos
サンプラー|Sampler|Muestreador|采样器|取樣器|ตัวสุ่มตัวอย่าง|Sampler|Amostrador
スケジューラー|Scheduler|Planificador|调度器|排程器|ตัวกำหนดตาราง|Scheduler|Agendador
LoRAモデル強度|LoRA model strength|Intensidad del modelo LoRA|LoRA 模型强度|LoRA 模型強度|ความแรงโมเดล LoRA|LoRA-Modellstärke|Intensidade do modelo LoRA
LoRA CLIP強度|LoRA CLIP strength|Intensidad CLIP del LoRA|LoRA CLIP 强度|LoRA CLIP 強度|ความแรง CLIP ของ LoRA|LoRA-CLIP-Stärke|Intensidade CLIP do LoRA
＋ ポジティブ|+ Positive prompt|+ Prompt positivo|＋ 正向提示词|＋ 正向提示詞|+ พรอมต์เชิงบวก|+ Positiver Prompt|+ Prompt positivo
− ネガティブ|- Negative prompt|- Prompt negativo|− 负向提示词|− 負向提示詞|- พรอมต์เชิงลบ|- Negativer Prompt|- Prompt negativo
追加プロンプト（1行に1種類）|Prompt variants (one per line)|Variantes de prompt (una por línea)|追加提示词（每行一种）|附加提示詞（每行一種）|พรอมต์เสริม (หนึ่งแบบต่อบรรทัด)|Promptvarianten (eine pro Zeile)|Variantes de prompt (uma por linha)
適用|Apply|Aplicar|应用|套用|ใช้|Übernehmen|Aplicar
生成中|Generating|Generando|生成中|生成中|กำลังสร้างภาพ|Wird generiert|Gerando
待機中|Waiting|En espera|等待中|等待中|กำลังรอ|Wartet|Aguardando
停止処理中|Stopping|Deteniendo|正在停止|正在停止|กำลังหยุด|Wird angehalten|Parando
停止済み|Stopped|Detenido|已停止|已停止|หยุดแล้ว|Angehalten|Parado
完了|Completed|Completado|已完成|已完成|เสร็จแล้ว|Abgeschlossen|Concluído
エラー|Error|Error|错误|錯誤|ข้อผิดพลาด|Fehler|Erro
第{cycle}周 / {index}. {name}  {image}/{count}枚|Cycle {cycle} / {index}. {name}  {image}/{count} images|Ciclo {cycle} / {index}. {name}  {image}/{count} imágenes|第 {cycle} 轮 / {index}. {name}  {image}/{count} 张|第 {cycle} 輪 / {index}. {name}  {image}/{count} 張|รอบ {cycle} / {index}. {name}  {image}/{count} ภาพ|Durchlauf {cycle} / {index}. {name}  {image}/{count} Bilder|Ciclo {cycle} / {index}. {name}  {image}/{count} imagens
{status}  保存済み {count}枚|{status}  {count} images saved|{status}  {count} imágenes guardadas|{status}  已保存 {count} 张|{status}  已儲存 {count} 張|{status}  บันทึกแล้ว {count} ภาพ|{status}  {count} Bilder gespeichert|{status}  {count} imagens salvas
連続生成を起動しています。|Starting the generation queue.|Iniciando la cola de generación.|正在启动生成队列。|正在啟動生成佇列。|กำลังเริ่มคิวสร้างภาพ|Generierungswarteschlange wird gestartet.|Iniciando a fila de geração.
停止を要求しました。実行中の画像が保存されたあとで止まります。|Stop requested. The worker will stop after saving the current image.|Parada solicitada. La cola se detendrá después de guardar la imagen actual.|已请求停止。保存当前图片后将停止。|已要求停止。儲存目前圖片後將停止。|ขอหยุดแล้ว คิวจะหยุดหลังบันทึกภาพปัจจุบัน|Stopp angefordert. Die Verarbeitung endet nach dem Speichern des aktuellen Bildes.|Parada solicitada. A fila vai parar após salvar a imagem atual.
起動エラー  {log}|Startup error  {log}|Error de inicio  {log}|启动错误  {log}|啟動錯誤  {log}|เริ่มงานไม่สำเร็จ  {log}|Startfehler  {log}|Erro ao iniciar  {log}
開始すると、Organizerを閉じたあとも順番に生成します。|Once started, jobs continue in order after Organizer closes.|Una vez iniciada, la cola sigue en orden al cerrar Organizer.|启动后，关闭 Organizer 也会继续按顺序生成。|啟動後，關閉 Organizer 也會繼續依序生成。|เมื่อเริ่มแล้ว งานจะดำเนินต่อไปตามลำดับหลังปิด Organizer|Nach dem Start laufen die Aufträge auch nach dem Schließen von Organizer der Reihe nach weiter.|Após iniciar, os trabalhos continuam em ordem mesmo depois de fechar o Organizer.
"""

MESSAGES = """モデルファイルを指定してください。|Choose a model file.|Selecciona un archivo de modelo.|Escolha um arquivo de modelo.
version 1 の連続生成計画を選択してください。|Select a version 1 continuous generation plan.|Selecciona un plan de generación continua de versión 1.|Selecione um plano de geração contínua da versão 1.
計画が別のアプリで更新されました。「計画を開く」で再読み込みしてください。|Another app updated the plan. Use Open plan to reload it.|Otra aplicación actualizó el plan. Usa Abrir plan para volver a cargarlo.|Outro aplicativo atualizou o plano. Use Abrir plano para recarregá-lo.
この計画には実行履歴があります。編集した計画は別名で保存してください。|This plan has run history. Save the edited plan under a new name.|Este plan tiene historial. Guarda el plan editado con otro nombre.|Este plano tem histórico de execução. Salve o plano editado com outro nome.
計画を保存すると、その場所を開けます。|Save the plan to open its folder.|Guarda el plan para abrir su carpeta.|Salve o plano para abrir sua pasta.
チェックポイント比較で、追加するモデルを選択してください。|Select the models to add in Checkpoint comparison.|Selecciona los modelos que quieres añadir en la comparación de checkpoints.|Selecione os modelos que deseja adicionar na comparação de checkpoints.
チェックポイント比較でLoRAファイルを指定してください。|Choose a LoRA file in Checkpoint comparison.|Selecciona un archivo LoRA en la comparación de checkpoints.|Escolha um arquivo LoRA na comparação de checkpoints.
チェックポイント、LoRA、ポジティブプロンプト、枚数を確認してください。|Check the checkpoint, LoRA, positive prompt and image count.|Revisa el checkpoint, el LoRA, el prompt positivo y la cantidad de imágenes.|Confira o checkpoint, o LoRA, o prompt positivo e a quantidade de imagens.
生成設定とComfyUIの画像出力先を指定してください。|Add a job and choose the ComfyUI image output folder.|Añade un trabajo y elige la carpeta de salida de ComfyUI.|Adicione uma tarefa e escolha a pasta de saída do ComfyUI.
この計画は完了済みです。新しく実行する場合は別名で保存してください。|This plan has finished. Save it under a new name to run it again.|Este plan ya terminó. Guárdalo con otro nombre para volver a ejecutarlo.|Este plano foi concluído. Salve-o com outro nome para executá-lo novamente.
接続を確認|Check connection|Comprobar conexión|Verificar conexão
ComfyUIの接続|ComfyUI connection|Conexión con ComfyUI|Conexão com o ComfyUI
接続できました。|Connected successfully.|Conexión correcta.|Conexão estabelecida.
接続できません。ComfyUIを起動し、ブラウザーに表示されたローカルURLを確認してください。|Could not connect. Start ComfyUI and check its local URL in the browser.|No se pudo conectar. Inicia ComfyUI y revisa su URL local en el navegador.|Não foi possível conectar. Inicie o ComfyUI e confira o URL local no navegador.
ComfyUIを先に起動し、表示されたローカルURLと画像出力先を指定します。|Start ComfyUI first and enter its local URL and image output folder.|Inicia ComfyUI e indica su URL local y su carpeta de imágenes.|Inicie o ComfyUI e informe o URL local e a pasta de imagens.
生成セット（チェックポイント / LoRA / サンプラー / スケジューラー）|Generation set (checkpoint / LoRA / sampler / scheduler)|Conjunto (checkpoint / LoRA / muestreador / planificador)|Conjunto (checkpoint / LoRA / amostrador / agendador)
生成セットを追加…|Add generation set…|Añadir conjunto…|Adicionar conjunto…
生成セットを編集…|Edit generation set…|Editar conjunto…|Editar conjunto…
設定の名前|Job name|Nombre del trabajo|Nome do trabalho
組み合わせ名を使う|Use combination as name|Usar la combinación como nombre|Usar a combinação como nome
モデル・生成条件|Models and generation settings|Modelos y ajustes de generación|Modelos e configurações de geração
選択中のモデル情報|Selected model information|Información del modelo seleccionado|Informações do modelo selecionado
トリガーワードを確認|Check trigger words|Consultar palabras de activación|Consultar palavras de ativação
モデル説明を表示|Show model description|Mostrar descripción del modelo|Mostrar descrição do modelo
＋の先頭に入れるトリガーワード|Trigger words at the start of the positive prompt|Palabras de activación al inicio del prompt positivo|Palavras de ativação no início do prompt positivo
確認した語を＋の先頭に追加|Add these words to the start of the positive prompt|Añadir estas palabras al inicio del prompt positivo|Adicionar estas palavras ao início do prompt positivo
送信順はトリガーワード → 共通の＋ → 画像ごとの＋追加です。|Order: trigger words, shared positive prompt, then image-specific additions.|Orden: activadores, prompt positivo común y añadidos por imagen.|Ordem: ativadores, prompt positivo comum e acréscimos por imagem.
全画像に使う＋プロンプト|Shared positive prompt|Prompt positivo común|Prompt positivo comum
全画像に使う−プロンプト|Shared negative prompt|Prompt negativo común|Prompt negativo comum
画像ごとの＋追加プロンプト（1行に1パターン）|Positive prompt additions (one pattern per line)|Añadidos al prompt positivo (un patrón por línea)|Acréscimos ao prompt positivo (um padrão por linha)
空欄なら共通の＋だけを使用。1行ずつ順番に使い、行数が少なければ複数枚に配分します。|Leave blank to use the shared prompt alone. Lines are used in order and spread across multiple images when needed.|Déjalo vacío para usar solo el prompt común. Las líneas se usan en orden y se reparten entre imágenes.|Deixe vazio para usar só o prompt comum. As linhas são usadas em ordem e distribuídas entre várias imagens.
シード値|Seed value|Valor de semilla|Valor da semente
シード方式|Seed behavior|Modo de semilla|Modo da semente
固定|Fixed|Fija|Fixa
増加|Increase|Aumentar|Aumentar
減少|Decrease|Disminuir|Diminuir
ランダム|Randomize|Aleatoria|Aleatória
サイズの候補|Size presets|Tamaños preestablecidos|Tamanhos predefinidos
手動で入力|Custom|Personalizado|Personalizado
正方形 1024 × 1024|Square 1024 × 1024|Cuadrado 1024 × 1024|Quadrado 1024 × 1024
縦長 832 × 1216|Portrait 832 × 1216|Vertical 832 × 1216|Vertical 832 × 1216
横長 1216 × 832|Landscape 1216 × 832|Horizontal 1216 × 832|Horizontal 1216 × 832
サイズの候補を選んだあとも、幅と高さを直接変更できます。|Width and height remain editable after choosing a preset.|Puedes editar el ancho y alto después de elegir un tamaño.|Você pode editar a largura e a altura após escolher um tamanho.
登録なし|None saved|Sin registrar|Sem registro
MLOに配布元の説明が保存されていません。|No publisher description is saved in MLO.|No hay descripción del autor guardada en MLO.|Nenhuma descrição do autor foi salva no MLO.
シード値は0以上の有効な64ビット整数を指定してください。|Enter a valid unsigned 64-bit seed.|Indica una semilla entera válida de 64 bits sin signo.|Informe uma semente inteira válida de 64 bits sem sinal.
＋追加プロンプトの行数は枚数以下にしてください。|Use no more addition lines than the image count.|Usa como máximo una línea de añadidos por imagen.|Use no máximo uma linha de acréscimos por imagem.
"""

for lines, languages in (
    (LABELS, ('en', 'es', 'zh-CN', 'zh-TW', 'th', 'de', 'pt-BR')),
    (MESSAGES, ('en', 'es', 'pt-BR')),
):
    for line in lines.strip().splitlines():
        key, *translations = line.split('|')
        for language, value in zip(languages, translations, strict=True):
            CATALOG[language].setdefault(key, value)
