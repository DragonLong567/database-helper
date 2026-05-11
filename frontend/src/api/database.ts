import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export interface ApiResponse<T> {
  code: number
  msg: string
  data: T
}

export interface SchemaList {
  schemas: string[]
}

export interface TableList {
  tables: string[]
}

export interface TableColumn {
  name: string
  type: string
  nullable: boolean
  primary_key: boolean
  default: string | null
}

export interface TableIndex {
  name: string
  columns: string[]
  unique: boolean
  primary: boolean
}

export interface TableInfo {
  name: string
  schema: string
  columns: TableColumn[]
  indexes: TableIndex[]
  row_count: number | null
}

export interface QueryResult {
  columns: string[]
  rows: any[][]
  row_count: number
  returned_rows: number
  truncated: boolean
  execution_time_ms: number
  has_error: boolean
  error_message: string | null
}

export interface QueryHistory {
  id: number
  connection_id: number
  sql: string
  executed_at: string
  execution_time_ms: number | null
  rows_returned: number | null
  has_error: boolean
  error_message: string | null
}

export interface RowOperationResult {
  success: boolean
  affected_rows: number
  execution_time_ms: number
  has_error: boolean
  error_message: string | null
}

export const databaseApi = {
  getSchemas: (connectionId: number) => api.get<ApiResponse<SchemaList>>(`/databases/${connectionId}/schemas`),
  getTables: (connectionId: number, schema?: string) =>
    api.get<ApiResponse<TableList>>(`/databases/${connectionId}/tables`, { params: { schema } }),
  getTableDetail: (connectionId: number, tableName: string, schema?: string) =>
    api.get<ApiResponse<TableInfo>>(`/databases/${connectionId}/tables/${tableName}`, { params: { schema } }),
  getTableData: (
    connectionId: number,
    tableName: string,
    schema?: string,
    page = 1,
    pageSize = 100,
    orderBy?: string,
    orderDesc = false
  ) =>
    api.get<ApiResponse<QueryResult>>(`/databases/${connectionId}/tables/${tableName}/data`, {
      params: { schema, page, page_size: pageSize, order_by: orderBy, order_desc: orderDesc },
    }),
}

export const queryApi = {
  execute: (connectionId: number, sql: string, schema?: string, limit?: number, timeout?: number) =>
    api.post<ApiResponse<QueryResult>>('/queries/execute', {
      connection_id: connectionId,
      sql,
      schema_name: schema,
      limit: limit ?? 1000,
      timeout: timeout ?? 30.0,
    }),
  getHistory: (connectionId: number, limit = 50) =>
    api.get<ApiResponse<{ items: QueryHistory[]; total: number }>>(`/queries/history/${connectionId}`, { params: { limit } }),
}

export const rowApi = {
  update: (connectionId: number, data: {
    table_name: string
    schema?: string
    primary_keys: Record<string, any>
    new_values: Record<string, any>
  }) =>
    api.post<ApiResponse<RowOperationResult>>(`/databases/${connectionId}/rows/update`, {
      connection_id: connectionId,
      ...data,
    }),
  delete: (connectionId: number, data: {
    table_name: string
    schema?: string
    primary_keys: Record<string, any>
  }) =>
    api.post<ApiResponse<RowOperationResult>>(`/databases/${connectionId}/rows/delete`, {
      connection_id: connectionId,
      ...data,
    }),
}