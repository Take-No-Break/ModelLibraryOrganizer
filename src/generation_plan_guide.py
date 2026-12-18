"""Copyable instructions for preparing an MLO generation plan with an AI."""


AI_GENERATION_PLAN_PROMPT = r'''Model Library Organizer（MLO）の「生成計画をインポート…」で開けるJSONを作ってください。モデルの組み合わせ、実行順、枚数、プロンプト、生成設定は私の指定に従ってください。URL、出力先、モデルの相対パスが不明なら私に確認してください。完成したら、コメントやコードフェンスなしのUTF-8 JSONだけを返してください。

■ 構成と実行
・version は 4。jobs の順に各セットを実行します。repeat は通常 false。true のときだけ最後のセットから先頭に戻ります。managed_output: true にすると、生成物と生成設定を実行ごとに管理できます。
・ComfyUIは別途起動します。server は実際の起動アドレスとポートに合わせたローカルHTTP URLです。下の8188は例です。output_dir は、起動したComfyUIが実際に保存する既存フォルダーの絶対パスにしてください。Windowsのパスにバックスラッシュを使う場合はJSON内で二重にします。
・checkpoint と lora は、それぞれComfyUIのチェックポイント用・LoRA用フォルダーからの相対パスです。フォルダー名と拡張子まで含めてください。
・設定名 name は「チェックポイント / LoRA / サンプラー / スケジューラー」のように書くと確認しやすくなります。width と height は8の倍数にしてください。seed_mode は fixed（固定）、increase（増加）、decrease（減少）、randomize（ランダム）のいずれかです。
・sampler と scheduler にはKSamplerの設定値を使ってください。例は euler、dpmpp_2m と simple、karras です。Animaを指定された場合は diffusion_family に "anima" を入れ、checkpoint は diffusion_models、text_encoder は text_encoders、vae は vae からの相対パスを指定します。
・MLOは実行中・停止中の進行状況を別ファイルに保存します。設定を変更した計画は別名で保存してください。途中から再開する場合は、元の計画とその進行状況を使います。

■ プロンプト
・ComfyUIへ送る＋プロンプトは trigger（先頭に入れるモデルのトリガーワード）→ positive（全画像に共通する＋）→ variants（その画像に追加する＋）の順で、空欄を飛ばしてカンマで連結します。negative は全画像に共通する−プロンプトです。未確認のトリガーワードは推測せず、trigger を空欄にしてください。
・variants は文字列の配列で、空配列でも構いません。要素数は count 以下です。4枚に2行を指定すると、1行目は1～2枚目、2行目は3～4枚目に使われます。枚数や並びを厳密に指定するには、count と同じ行数にし、同じ内容を使う画像の分だけ同じ行を繰り返してください。
・たとえば148枚の構成は、先頭10枚を各1行、固定34ブロックを各3行、末尾4種類を各9行に展開します。プロンプトだけをやり取りする「固定プロンプト」のファイルとは、生成計画JSONの形式が異なります。

■ 任意のサンプラー比較
・opening_sampling は先頭10枚に使う、sampler と scheduler の組を10件指定する配列です。
・sampling_cycle は2種類のサンプラーと2種類のスケジューラーの全4組を指定する配列です。count が4の倍数のとき、4組を順に繰り返します。opening_sampling と同時には指定しません。不要なら両方省略してください。

■ 例（ファイル名、出力先、プロンプトは実際の指定に置き換えてください）
{
  "version": 4,
  "server": "http://127.0.0.1:8188",
  "output_dir": "C:/ComfyUI/output",
  "repeat": false,
  "managed_output": true,
  "jobs": [
    {
      "name": "Example checkpoint / Example LoRA / euler / simple",
      "checkpoint": "Anime/example_checkpoint.safetensors",
      "lora": "Style/example_lora.safetensors",
      "count": 4,
      "seed": 12345,
      "seed_mode": "fixed",
      "width": 832,
      "height": 1040,
      "steps": 24,
      "cfg": 5.0,
      "sampler": "euler",
      "scheduler": "simple",
      "strength_model": 0.65,
      "strength_clip": 0.65,
      "trigger": "",
      "positive": "highres, watercolor illustration, mountain train station",
      "negative": "watermark, text",
      "variants": ["morning light, blooming flowers", "evening light, falling snow"]
    }
  ]
}
'''
