#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODELS_DIR="${ROOT_DIR}/models"
mkdir -p "${MODELS_DIR}"

clone_if_missing() {
  local url="$1"
  local destination="$2"
  if [[ -d "${destination}/.git" ]]; then
    echo "Đã có: ${destination}"
  else
    git clone --depth 1 "${url}" "${destination}"
  fi
}

clone_if_missing https://github.com/advimman/lama.git "${MODELS_DIR}/lama"
clone_if_missing https://github.com/facebookresearch/sam2.git "${MODELS_DIR}/sam2"
clone_if_missing https://github.com/researchmm/STTN.git "${MODELS_DIR}/STTN"
clone_if_missing https://github.com/xinntao/Real-ESRGAN.git "${MODELS_DIR}/Real-ESRGAN"

echo
echo "Đã tải mã nguồn model."
echo "Tiếp theo tải checkpoint từ trang chính thức và cấu hình các biến *_COMMAND trong .env."

