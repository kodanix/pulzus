{{- define "pulzus.image" -}}
{{- if .Values.image.digest -}}
{{ .Values.image.repository }}@{{ .Values.image.digest }}
{{- else -}}
{{ .Values.image.repository }}:{{ .Values.image.tag }}
{{- end -}}
{{- end -}}

{{- define "pulzus.labels" -}}
app.kubernetes.io/part-of: pulzus
app.kubernetes.io/managed-by: {{ .Release.Service }}
pulzus/environment: {{ .Values.environment }}
{{- end -}}

{{- define "pulzus.podSecurity" -}}
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  seccompProfile: { type: RuntimeDefault }
{{- end -}}

{{- define "pulzus.containerSecurity" -}}
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities: { drop: [ALL] }
{{- end -}}

{{- define "pulzus.dbEnv" -}}
- name: DB_HOST
  value: pulzus-db
- name: DB_PASSWORD_FILE
  value: /run/secrets/db/password
{{- end -}}

{{- define "pulzus.dbVolume" -}}
- name: db-secret
  secret:
    secretName: {{ .Values.database.existingSecret }}
    items: [{ key: password, path: password }]
{{- end -}}

{{- define "pulzus.dbMount" -}}
- name: db-secret
  mountPath: /run/secrets/db
  readOnly: true
{{- end -}}
