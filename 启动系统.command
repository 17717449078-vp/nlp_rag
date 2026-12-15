#!/bin/zsh
cd "${0:A:h}/rag_project" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export TOKENIZERS_PARALLELISM=false
if [[ ! -x .runtime/bin/python ]]; then
  echo "首次运行请先按 README.md 安装 Python 环境和依赖。"
  read "?按回车关闭。"
  exit 1
fi
echo "正在加载六章讲义和本地检索模型，准备好后会自动打开网页。"
.runtime/bin/python -u demo.py --open
if [[ $? != 0 ]]; then
  read "?启动失败，请查看上方提示。按回车关闭。"
fi
