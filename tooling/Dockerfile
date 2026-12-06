# Toolbox: everything the Kubernetes/GitOps/IaC lab needs, pinned and checksum-verified,
# so the host only needs Docker. Same pattern as the course challenge tooling.
FROM docker:27.5.1-cli
ARG TARGETARCH
ARG KIND=v0.33.0 KUBECTL=v1.34.1 HELM=v4.3.0 TOFU=1.12.6 KUBECONFORM=v0.7.0
# ansible 14.7.0 = ansible-core 2.21.7 + kubernetes.core 6.6.0 (2.22 needs Python 3.13; Alpine 3.21 has 3.12).
ARG ANSIBLE=14.7.0 K8S_CLIENT=37.0.3
RUN apk add --no-cache bash curl git python3 py3-pip py3-yaml ca-certificates \
 && pip install --no-cache-dir --break-system-packages "ansible==${ANSIBLE}" "kubernetes==${K8S_CLIENT}" \
 && case "$TARGETARCH" in amd64|arm64) ;; *) echo "unsupported arch" >&2; exit 2;; esac \
 && cd /tmp \
 && curl -fsSLo kind "https://github.com/kubernetes-sigs/kind/releases/download/${KIND}/kind-linux-${TARGETARCH}" \
 && curl -fsSL "https://github.com/kubernetes-sigs/kind/releases/download/${KIND}/kind-linux-${TARGETARCH}.sha256sum" | sed "s@kind-linux-${TARGETARCH}@kind@" | sha256sum -c - \
 && curl -fsSLo kubectl "https://dl.k8s.io/release/${KUBECTL}/bin/linux/${TARGETARCH}/kubectl" \
 && echo "$(curl -fsSL https://dl.k8s.io/release/${KUBECTL}/bin/linux/${TARGETARCH}/kubectl.sha256)  kubectl" | sha256sum -c - \
 && curl -fsSLo helm.tgz "https://get.helm.sh/helm-${HELM}-linux-${TARGETARCH}.tar.gz" \
 && curl -fsSL "https://get.helm.sh/helm-${HELM}-linux-${TARGETARCH}.tar.gz.sha256sum" | sed "s@helm-${HELM}-linux-${TARGETARCH}.tar.gz@helm.tgz@" | sha256sum -c - \
 && tar -xzf helm.tgz && mv linux-${TARGETARCH}/helm helm \
 && curl -fsSLo tofu.zip "https://github.com/opentofu/opentofu/releases/download/v${TOFU}/tofu_${TOFU}_linux_${TARGETARCH}.zip" \
 && curl -fsSL "https://github.com/opentofu/opentofu/releases/download/v${TOFU}/tofu_${TOFU}_SHA256SUMS" | grep " tofu_${TOFU}_linux_${TARGETARCH}.zip$" | sed "s@tofu_${TOFU}_linux_${TARGETARCH}.zip@tofu.zip@" | sha256sum -c - \
 && unzip -q tofu.zip tofu \
 && curl -fsSLo kc.tgz "https://github.com/yannh/kubeconform/releases/download/${KUBECONFORM}/kubeconform-linux-${TARGETARCH}.tar.gz" \
 && curl -fsSL "https://github.com/yannh/kubeconform/releases/download/${KUBECONFORM}/CHECKSUMS" | grep " kubeconform-linux-${TARGETARCH}.tar.gz$" | sed "s@kubeconform-linux-${TARGETARCH}.tar.gz@kc.tgz@" | sha256sum -c - \
 && tar -xzf kc.tgz kubeconform \
 && install -m 0755 kind kubectl helm tofu kubeconform /usr/local/bin/ \
 && rm -rf /tmp/*
ENV KIND_EXPERIMENTAL_PROVIDER=docker
