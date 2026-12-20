{{- define "static-sites.image-updater" }}
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: static-site-updater
  namespace: {{ .namespace }}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: static-site-updater
  namespace: {{ .namespace }}
rules:
  - apiGroups: [apps]
    resources: [deployments]
    resourceNames: [site]
    verbs: [get, patch]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: static-site-updater
  namespace: {{ .namespace }}
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: static-site-updater
subjects:
  - kind: ServiceAccount
    name: static-site-updater
    namespace: {{ .namespace }}
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: static-site-updater
  namespace: {{ .namespace }}
data:
  update_image.py: |-
    {{- .files.Get "update_image.py" | nindent 4 }}
---
apiVersion: batch/v1
kind: CronJob
metadata:
  name: static-site-updater
  namespace: {{ .namespace }}
spec:
  schedule: "*/2 * * * *"
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 1
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      activeDeadlineSeconds: 60
      backoffLimit: 0
      template:
        spec:
          serviceAccountName: static-site-updater
          automountServiceAccountToken: false
          restartPolicy: Never
          securityContext:
            runAsNonRoot: true
            runAsUser: 65532
            runAsGroup: 65532
            fsGroup: 65532
            seccompProfile:
              type: RuntimeDefault
          initContainers:
            - name: resolve-image
              image: gcr.io/go-containerregistry/crane/debug:v0.21.5@sha256:22de5fee4326edae01a568c5a53b69c755901c5f5aa1c06a7c907bef18937356
              command: [/busybox/sh, -ec]
              args:
                - /ko-app/crane digest --full-ref -- "$CONTENT_IMAGE" > /release/image
              env:
                - name: CONTENT_IMAGE
                  value: {{ .image | quote }}
              securityContext:
                allowPrivilegeEscalation: false
                readOnlyRootFilesystem: true
                capabilities:
                  drop: [ALL]
              volumeMounts:
                - name: release
                  mountPath: /release
          containers:
            - name: update-image
              image: docker.io/library/python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e
              command: [python, -B, /updater/update_image.py]
              env:
                - name: CONTENT_IMAGE
                  value: {{ .image | quote }}
                - name: POD_NAMESPACE
                  valueFrom:
                    fieldRef:
                      fieldPath: metadata.namespace
              resources:
                requests:
                  cpu: 5m
                  memory: 16Mi
                limits:
                  memory: 64Mi
              securityContext:
                allowPrivilegeEscalation: false
                readOnlyRootFilesystem: true
                capabilities:
                  drop: [ALL]
              volumeMounts:
                - name: updater
                  mountPath: /updater
                  readOnly: true
                - name: release
                  mountPath: /release
                  readOnly: true
                - name: kubernetes-api
                  mountPath: /var/run/secrets/kubernetes.io/serviceaccount
                  readOnly: true
          volumes:
            - name: updater
              configMap:
                name: static-site-updater
            - name: release
              emptyDir: {}
            - name: kubernetes-api
              projected:
                sources:
                  - serviceAccountToken:
                      path: token
                  - configMap:
                      name: kube-root-ca.crt
                      items:
                        - key: ca.crt
                          path: ca.crt
{{- end }}
