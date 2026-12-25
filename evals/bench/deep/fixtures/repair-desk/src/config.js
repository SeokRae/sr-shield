'use strict'

module.exports = {
  port: Number(process.env.PORT || 8080),
  dbPath: process.env.DB_PATH || ':memory:',
  courierSecret: process.env.COURIER_SECRET || '',
  supplierSecret: process.env.SUPPLIER_SECRET || '',
  intakeSecret: process.env.INTAKE_SECRET || '',
}
