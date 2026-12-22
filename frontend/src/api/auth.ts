import client from './client'
import type { LoginRequest, LoginResponse, User, RegisterRequest } from '@/types'

export async function login(data: LoginRequest): Promise<LoginResponse> {
  const res = await client.post('/auth/login', data)
  return res.data
}

export async function register(data: RegisterRequest): Promise<User> {
  const res = await client.post('/auth/register', data)
  return res.data
}

export async function getMe(): Promise<User> {
  const res = await client.get('/auth/me')
  return res.data
}
