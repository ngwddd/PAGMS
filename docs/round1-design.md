# Round 1 design trace

| Frozen relationship | SQLite representation |
| --- | --- |
| Artist to Artwork | Artwork.ArtistID, required restrictive FK |
| ArtType to Artwork | Artwork.TypeID, required restrictive FK |
| Artwork to Acquisition | Acquisition.ArtID, required restrictive FK |
| Customer to Sale | Sale.CustomerID, required restrictive FK |
| Acquisition to Sale | Sale.AcquisitionID, required restrictive FK with UNIQUE |
| Unique category and registered email | ArtType.TypeName and Customer.Email, UNIQUE with NOCASE and Unicode service checks |

No change to the frozen six entities, 32 fields, optionality or cardinality. The
indexes support reference checks and date filters. STRICT types, CHECK and
triggers implement the dictionary and holding-period rules. The SQL schema uses
the listed field names and text lengths from the frozen data dictionary.

| Number | Evidence source | Tables |
| --- | --- | --- |
| Q01 | database/queries/Q01.sql | Artwork, Artist, ArtType |
| Q02 | database/queries/Q02.sql | Artist |
| Q03 | database/queries/Q03.sql | Customer |
| Q04 | database/queries/Q04.sql | Acquisition, Artwork, Artist, ArtType, Sale |
| Q05 | database/queries/Q05.sql | Sale |
| Q06 | database/queries/Q06.sql | Acquisition, Sale |
| Q07 | database/queries/Q07.sql | Sale, Acquisition, Artwork, Artist |
| Q08 | database/queries/Q08.sql | Sale, Acquisition, Artwork, ArtType |
| Q09 | database/queries/Q09.sql | Customer, Sale, Acquisition, Artwork |
| Q10 | database/queries/Q10.sql | Customer, Sale |
| Q11 | database/queries/Q11.sql | Sale, Acquisition, Artwork |
| Q12 | database/queries/Q12.sql | Artwork, Acquisition, Sale, Customer |
| Q13 | pagms/records.py, Records.create | All six |
| Q14 | pagms/records.py, Records.update | Artist, ArtType, Artwork, Customer, open Acquisition |
| Q15 | pagms/records.py, Records.delete | Unreferenced Artist, ArtType, Artwork, Customer and confirmed open Acquisition |

---

## 中文设计说明

SQLite 保留冻结设计的六张表、32 个字段和五个必填外键。每个收购批次最多关联一笔销售，艺术品、客户或分类之间的引用受外键保护。数据库使用 STRICT 表、CHECK 约束和触发器检查字段范围及交易时序。

Q01–Q04 处理作品、艺术家、客户检索和可售库存。Q05–Q08 计算销售及库存汇总。Q09–Q12 查询购买历史、注册非买家、毛利和收购历史。Q13–Q15 由统一的 Python 服务执行新增、编辑和删除，并对依赖关系及历史数据做校验。英文表格保留了逐条查询与源码的映射。
