import { labels, paymentOptions } from './domain'

export type Field = {
  key: string
  label: string
  type?: 'text' | 'note' | 'integer' | 'decimal' | 'date' | 'password' | 'boolean' | 'pick' | 'lookup'
  required?: boolean
  options?: { key: string; name: string }[]
  endpoint?: string
  labelKey?: string
  filters?: Record<string, unknown>
}
const field = (key: string, label: string, type?: Field['type'], required = false): Field => ({ key, label, type, required })
const choice = (values: string[]) => values.map(key => ({ key, name: labels[key] || key }))
const note = field('note', '备注', 'note')
const active = field('active', '启用', 'boolean')
const vehicle: Field = { key: 'vehicle_id', label: '车辆', type: 'lookup', endpoint: '/vehicles', labelKey: 'plate', required: true }
const driver: Field = { key: 'driver_id', label: '司机', type: 'lookup', endpoint: '/drivers' }

export const detailFields: Record<string, Field[]> = {
  fuel: [field('liters', '加油量（升）', 'decimal'), field('price_per_liter', '燃油单价（元/升）', 'decimal'),
    field('fuel_type', '油品类型'), field('mileage', '当前里程（公里）', 'integer'), field('station', '加油站')],
  repair: [field('item', '维修项目'), field('workshop', '修理厂'), field('fault', '故障描述', 'note'), field('mileage', '维修里程（公里）', 'integer')],
  maintenance: [field('item', '保养项目'), field('mileage', '保养里程（公里）', 'integer'), field('next_mileage', '下次保养里程（公里）', 'integer')],
  tires: [field('tire_model', '轮胎型号'), field('quantity', '数量', 'integer'), field('location', '更换位置')],
  toll: [field('section', '高速路段'), field('station', '收费站')],
}
export const forms: Record<string, { name: string; fields: Field[] }> = {
  vehicles: { name: '车辆', fields: [field('plate', '车牌号', 'text', true), field('brand', '品牌'), field('model', '车型'),
    field('kind', '车辆类型'), field('capacity_kg', '载重（公斤）', 'integer'), field('purchased_on', '购买日期', 'date'),
    field('initial_km', '初始里程（公里）', 'integer'), field('current_km', '当前里程（公里）', 'integer'),
    { ...field('status', '车辆状态', 'pick', true), options: choice(['active', 'repair', 'inactive']) }, note] },
  drivers: { name: '司机', fields: [field('name', '姓名', 'text', true), field('phone', '联系电话', 'text', true),
    field('username', '登录账号', 'text', true), field('password', '初始密码', 'password', true),
    field('hired_on', '入职日期', 'date'), active, note] },
  customers: { name: '客户', fields: [field('name', '客户名称', 'text', true), field('phone', '联系电话'), active, note] },
  categories: { name: '费用分类', fields: [field('name', '分类名称', 'text', true), active] },
  company: { name: '公司基础信息', fields: [field('name', '公司名称', 'text', true), field('phone', '联系电话'), field('address', '地址')] },
  incomes: { name: '运输收入', fields: [field('reference', '运输业务编号', 'text', true), vehicle, driver,
    { ...field('customer_id', '客户', 'lookup', true), endpoint: '/customers', filters: { active: true } },
    field('trip_date', '运输日期', 'date', true), field('origin', '运输起点'), field('destination', '运输终点'),
    field('base_fen', '基础运费（元）', 'decimal', true), field('extra_fen', '附加收入（元）', 'decimal'), note] },
  expenses: { name: '车辆费用', fields: [vehicle, driver,
    { ...field('category_id', '费用类别', 'lookup', true), endpoint: '/categories', filters: { active: true } },
    field('amount_fen', '实际金额（元）', 'decimal', true), field('occurred_on', '发生日期', 'date', true),
    { ...field('payment', '支付方式', 'pick', true), options: choice(paymentOptions) }, note] },
  assignment: { name: '分配车辆', fields: [{ ...vehicle, required: false }] },
  reset: { name: '重置司机密码', fields: [field('password', '新密码', 'password', true), field('confirm', '确认新密码', 'password', true)] },
  password: { name: '修改密码', fields: [field('old_password', '当前密码', 'password', true),
    field('new_password', '新密码', 'password', true), field('confirm', '确认新密码', 'password', true)] },
  wechat: { name: '微信账号', fields: [field('password', '当前账号密码', 'password', true)] },
  receipt: { name: '登记实际收款', fields: [field('amount_fen', '收款金额（元）', 'decimal', true),
    field('paid_on', '收款日期', 'date', true), field('method', '收款方式', 'text', true), field('reference', '收款凭据编号', 'text', true), note] },
  reimburse: { name: '确认报销', fields: [field('paid_on', '报销日期', 'date', true), field('method', '报销方式', 'text', true), note] },
  reverse: { name: '更正报销付款', fields: [field('reversed_on', '付款更正日期', 'date', true), field('reason', '更正原因', 'note', true)] },
  revoke: { name: '撤销费用', fields: [field('reason', '撤销原因', 'note', true)] },
  reject: { name: '驳回费用', fields: [field('note', '驳回原因', 'note', true)] },
}
