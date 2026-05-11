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

export interface Connection {
  id: number
  name: string
  db_type: string
  host: string
  port: number
  username: string
  database: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ConnectionCreate {
  name: string
  db_type: string
  host: string
  port: number
  username: string
  password: string
  database: string
}

export interface ConnectionUpdate {
  name?: string
  host?: string
  port?: number
  username?: string
  password?: string
  database?: string
  is_active?: boolean
}

export interface TestConnection {
  host: string
  port: number
  username: string
  password: string
  database: string
  db_type: string
}

export const connectionApi = {
  list: () => api.get<ApiResponse<Connection[]>>('/connections'),
  get: (id: number) => api.get<ApiResponse<Connection>>(`/connections/${id}`),
  create: (data: ConnectionCreate) => api.post<ApiResponse<Connection>>('/connections', data),
  update: (id: number, data: ConnectionUpdate) => api.put<ApiResponse<Connection>>(`/connections/${id}`, data),
  delete: (id: number) => api.delete<ApiResponse<null>>(`/connections/${id}`),
  test: (data: TestConnection) => api.post<ApiResponse<null>>('/connections/test', data),
}