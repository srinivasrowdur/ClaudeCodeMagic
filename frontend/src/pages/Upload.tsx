import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import { useMutation } from '@tanstack/react-query'
import {
  Upload as UploadIcon,
  FileText,
  CheckCircle,
  XCircle,
  Loader2,
  X
} from 'lucide-react'
import { contractsApi } from '../services/api'
import clsx from 'clsx'

interface UploadedFile {
  file: File
  status: 'pending' | 'uploading' | 'success' | 'error'
  contractId?: string
  error?: string
}

export default function Upload() {
  const navigate = useNavigate()
  const [files, setFiles] = useState<UploadedFile[]>([])

  const uploadMutation = useMutation({
    mutationFn: contractsApi.upload,
  })

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const newFiles = acceptedFiles.map(file => ({
      file,
      status: 'pending' as const,
    }))
    setFiles(prev => [...prev, ...newFiles])
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
      'text/plain': ['.txt'],
    },
    maxSize: 50 * 1024 * 1024, // 50MB
  })

  const handleUpload = async () => {
    for (let i = 0; i < files.length; i++) {
      if (files[i].status !== 'pending') continue

      setFiles(prev =>
        prev.map((f, idx) =>
          idx === i ? { ...f, status: 'uploading' } : f
        )
      )

      try {
        const result = await uploadMutation.mutateAsync(files[i].file)
        setFiles(prev =>
          prev.map((f, idx) =>
            idx === i ? { ...f, status: 'success', contractId: result.id } : f
          )
        )
      } catch (error: any) {
        setFiles(prev =>
          prev.map((f, idx) =>
            idx === i ? { ...f, status: 'error', error: error.message } : f
          )
        )
      }
    }
  }

  const removeFile = (index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }

  const pendingCount = files.filter(f => f.status === 'pending').length
  const successCount = files.filter(f => f.status === 'success').length
  const uploadingCount = files.filter(f => f.status === 'uploading').length

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6 animate-fade-in">
      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={clsx(
          "border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all",
          isDragActive
            ? "border-primary-500 bg-primary-50"
            : "border-gray-200 hover:border-gray-300 hover:bg-gray-50"
        )}
      >
        <input {...getInputProps()} />
        <div className="w-16 h-16 mx-auto bg-gray-100 rounded-2xl flex items-center justify-center mb-4">
          <UploadIcon className={clsx(
            "w-8 h-8",
            isDragActive ? "text-primary-500" : "text-gray-400"
          )} />
        </div>
        <h3 className="text-lg font-semibold text-gray-900">
          {isDragActive ? 'Drop files here' : 'Upload contracts'}
        </h3>
        <p className="text-gray-500 mt-2">
          Drag and drop files here, or click to browse
        </p>
        <p className="text-sm text-gray-400 mt-2">
          Supports PDF, DOCX, DOC, TXT (max 50MB)
        </p>
      </div>

      {/* Files List */}
      {files.length > 0 && (
        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="p-4 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-gray-900">
                Selected Files ({files.length})
              </h3>
              {pendingCount > 0 && (
                <button
                  onClick={handleUpload}
                  disabled={uploadingCount > 0}
                  className="px-4 py-2 bg-primary-500 text-white rounded-xl text-sm font-medium hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {uploadingCount > 0 ? (
                    <span className="flex items-center gap-2">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Uploading...
                    </span>
                  ) : (
                    `Upload ${pendingCount} file${pendingCount > 1 ? 's' : ''}`
                  )}
                </button>
              )}
            </div>
          </div>

          <div className="divide-y divide-gray-100">
            {files.map((file, index) => (
              <div
                key={index}
                className="flex items-center justify-between p-4"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className={clsx(
                    "w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0",
                    file.status === 'success' ? 'bg-green-100' :
                    file.status === 'error' ? 'bg-red-100' :
                    file.status === 'uploading' ? 'bg-blue-100' :
                    'bg-gray-100'
                  )}>
                    {file.status === 'uploading' ? (
                      <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />
                    ) : file.status === 'success' ? (
                      <CheckCircle className="w-5 h-5 text-green-500" />
                    ) : file.status === 'error' ? (
                      <XCircle className="w-5 h-5 text-red-500" />
                    ) : (
                      <FileText className="w-5 h-5 text-gray-500" />
                    )}
                  </div>
                  <div className="min-w-0">
                    <p className="font-medium text-gray-900 truncate">
                      {file.file.name}
                    </p>
                    <p className="text-sm text-gray-500">
                      {formatFileSize(file.file.size)}
                      {file.error && (
                        <span className="text-red-500 ml-2">• {file.error}</span>
                      )}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3 ml-4">
                  {file.status === 'success' && file.contractId && (
                    <button
                      onClick={() => navigate(`/contracts/${file.contractId}`)}
                      className="text-sm text-primary-500 hover:text-primary-600"
                    >
                      View
                    </button>
                  )}
                  <button
                    onClick={() => removeFile(index)}
                    className="p-1 hover:bg-gray-100 rounded-lg text-gray-400 hover:text-gray-600"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Success Message */}
      {successCount > 0 && successCount === files.length && (
        <div className="bg-green-50 border border-green-200 rounded-2xl p-6 text-center">
          <CheckCircle className="w-12 h-12 text-green-500 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-green-900">
            All files uploaded successfully!
          </h3>
          <p className="text-green-700 mt-2">
            Your contracts are being processed. This may take a few minutes.
          </p>
          <div className="flex justify-center gap-3 mt-6">
            <button
              onClick={() => setFiles([])}
              className="px-4 py-2 border border-green-300 text-green-700 rounded-xl text-sm font-medium hover:bg-green-100 transition-colors"
            >
              Upload More
            </button>
            <button
              onClick={() => navigate('/contracts')}
              className="px-4 py-2 bg-green-600 text-white rounded-xl text-sm font-medium hover:bg-green-700 transition-colors"
            >
              View Contracts
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
