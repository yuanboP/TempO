// perfprep-destination: Sources/NIOCore/PerfprepMultipleIntegers.swift
// Functionally correct composition used as the regressed reference.
// Add this file under Sources/NIOCore in the pre-change checkout.

extension ByteBuffer {
    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2).Type = (T1, T2).self
    ) -> (T1, T2)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        return (value1, value2)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2).Type = (T1, T2).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3).Type = (T1, T2, T3).self
    ) -> (T1, T2, T3)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        return (value1, value2, value3)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3).Type = (T1, T2, T3).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4).Type = (T1, T2, T3, T4).self
    ) -> (T1, T2, T3, T4)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        return (value1, value2, value3, value4)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4).Type = (T1, T2, T3, T4).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5).Type = (T1, T2, T3, T4, T5).self
    ) -> (T1, T2, T3, T4, T5)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        return (value1, value2, value3, value4, value5)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5).Type = (T1, T2, T3, T4, T5).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6).Type = (T1, T2, T3, T4, T5, T6).self
    ) -> (T1, T2, T3, T4, T5, T6)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        return (value1, value2, value3, value4, value5, value6)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6).Type = (T1, T2, T3, T4, T5, T6).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7).Type = (T1, T2, T3, T4, T5, T6, T7).self
    ) -> (T1, T2, T3, T4, T5, T6, T7)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        return (value1, value2, value3, value4, value5, value6, value7)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7).Type = (T1, T2, T3, T4, T5, T6, T7).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8).Type = (T1, T2, T3, T4, T5, T6, T7, T8).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8).Type = (T1, T2, T3, T4, T5, T6, T7, T8).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        guard let value10: T10 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T10>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9, value10)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        _ value10: T10,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        let written10 = self.setInteger(value10, at: offset, endianness: endianness)
        bytesWritten &+= written10
        offset &+= written10
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        guard let value10: T10 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T10>.size
        guard let value11: T11 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T11>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9, value10, value11)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        _ value10: T10,
        _ value11: T11,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        let written10 = self.setInteger(value10, at: offset, endianness: endianness)
        bytesWritten &+= written10
        offset &+= written10
        let written11 = self.setInteger(value11, at: offset, endianness: endianness)
        bytesWritten &+= written11
        offset &+= written11
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        guard let value10: T10 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T10>.size
        guard let value11: T11 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T11>.size
        guard let value12: T12 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T12>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9, value10, value11, value12)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        _ value10: T10,
        _ value11: T11,
        _ value12: T12,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        let written10 = self.setInteger(value10, at: offset, endianness: endianness)
        bytesWritten &+= written10
        offset &+= written10
        let written11 = self.setInteger(value11, at: offset, endianness: endianness)
        bytesWritten &+= written11
        offset &+= written11
        let written12 = self.setInteger(value12, at: offset, endianness: endianness)
        bytesWritten &+= written12
        offset &+= written12
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger, T13: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        guard let value10: T10 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T10>.size
        guard let value11: T11 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T11>.size
        guard let value12: T12 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T12>.size
        guard let value13: T13 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T13>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9, value10, value11, value12, value13)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger, T13: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        _ value10: T10,
        _ value11: T11,
        _ value12: T12,
        _ value13: T13,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        let written10 = self.setInteger(value10, at: offset, endianness: endianness)
        bytesWritten &+= written10
        offset &+= written10
        let written11 = self.setInteger(value11, at: offset, endianness: endianness)
        bytesWritten &+= written11
        offset &+= written11
        let written12 = self.setInteger(value12, at: offset, endianness: endianness)
        bytesWritten &+= written12
        offset &+= written12
        let written13 = self.setInteger(value13, at: offset, endianness: endianness)
        bytesWritten &+= written13
        offset &+= written13
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger, T13: FixedWidthInteger, T14: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        guard let value10: T10 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T10>.size
        guard let value11: T11 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T11>.size
        guard let value12: T12 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T12>.size
        guard let value13: T13 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T13>.size
        guard let value14: T14 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T14>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9, value10, value11, value12, value13, value14)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger, T13: FixedWidthInteger, T14: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        _ value10: T10,
        _ value11: T11,
        _ value12: T12,
        _ value13: T13,
        _ value14: T14,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        let written10 = self.setInteger(value10, at: offset, endianness: endianness)
        bytesWritten &+= written10
        offset &+= written10
        let written11 = self.setInteger(value11, at: offset, endianness: endianness)
        bytesWritten &+= written11
        offset &+= written11
        let written12 = self.setInteger(value12, at: offset, endianness: endianness)
        bytesWritten &+= written12
        offset &+= written12
        let written13 = self.setInteger(value13, at: offset, endianness: endianness)
        bytesWritten &+= written13
        offset &+= written13
        let written14 = self.setInteger(value14, at: offset, endianness: endianness)
        bytesWritten &+= written14
        offset &+= written14
        return bytesWritten
    }

    @inlinable
    @_alwaysEmitIntoClient
    public func getMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger, T13: FixedWidthInteger, T14: FixedWidthInteger, T15: FixedWidthInteger>(
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15).self
    ) -> (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15)? {
        var offset = index
        guard let value1: T1 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T1>.size
        guard let value2: T2 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T2>.size
        guard let value3: T3 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T3>.size
        guard let value4: T4 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T4>.size
        guard let value5: T5 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T5>.size
        guard let value6: T6 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T6>.size
        guard let value7: T7 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T7>.size
        guard let value8: T8 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T8>.size
        guard let value9: T9 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T9>.size
        guard let value10: T10 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T10>.size
        guard let value11: T11 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T11>.size
        guard let value12: T12 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T12>.size
        guard let value13: T13 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T13>.size
        guard let value14: T14 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T14>.size
        guard let value15: T15 = self.getInteger(at: offset, endianness: endianness) else { return nil }
        offset &+= MemoryLayout<T15>.size
        return (value1, value2, value3, value4, value5, value6, value7, value8, value9, value10, value11, value12, value13, value14, value15)
    }

    @inlinable
    @_alwaysEmitIntoClient
    @discardableResult
    public mutating func setMultipleIntegers<T1: FixedWidthInteger, T2: FixedWidthInteger, T3: FixedWidthInteger, T4: FixedWidthInteger, T5: FixedWidthInteger, T6: FixedWidthInteger, T7: FixedWidthInteger, T8: FixedWidthInteger, T9: FixedWidthInteger, T10: FixedWidthInteger, T11: FixedWidthInteger, T12: FixedWidthInteger, T13: FixedWidthInteger, T14: FixedWidthInteger, T15: FixedWidthInteger>(
        _ value1: T1,
        _ value2: T2,
        _ value3: T3,
        _ value4: T4,
        _ value5: T5,
        _ value6: T6,
        _ value7: T7,
        _ value8: T8,
        _ value9: T9,
        _ value10: T10,
        _ value11: T11,
        _ value12: T12,
        _ value13: T13,
        _ value14: T14,
        _ value15: T15,
        at index: Int,
        endianness: Endianness = .big,
        as: (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15).Type = (T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15).self
    ) -> Int {
        var offset = index
        var bytesWritten = 0
        let written1 = self.setInteger(value1, at: offset, endianness: endianness)
        bytesWritten &+= written1
        offset &+= written1
        let written2 = self.setInteger(value2, at: offset, endianness: endianness)
        bytesWritten &+= written2
        offset &+= written2
        let written3 = self.setInteger(value3, at: offset, endianness: endianness)
        bytesWritten &+= written3
        offset &+= written3
        let written4 = self.setInteger(value4, at: offset, endianness: endianness)
        bytesWritten &+= written4
        offset &+= written4
        let written5 = self.setInteger(value5, at: offset, endianness: endianness)
        bytesWritten &+= written5
        offset &+= written5
        let written6 = self.setInteger(value6, at: offset, endianness: endianness)
        bytesWritten &+= written6
        offset &+= written6
        let written7 = self.setInteger(value7, at: offset, endianness: endianness)
        bytesWritten &+= written7
        offset &+= written7
        let written8 = self.setInteger(value8, at: offset, endianness: endianness)
        bytesWritten &+= written8
        offset &+= written8
        let written9 = self.setInteger(value9, at: offset, endianness: endianness)
        bytesWritten &+= written9
        offset &+= written9
        let written10 = self.setInteger(value10, at: offset, endianness: endianness)
        bytesWritten &+= written10
        offset &+= written10
        let written11 = self.setInteger(value11, at: offset, endianness: endianness)
        bytesWritten &+= written11
        offset &+= written11
        let written12 = self.setInteger(value12, at: offset, endianness: endianness)
        bytesWritten &+= written12
        offset &+= written12
        let written13 = self.setInteger(value13, at: offset, endianness: endianness)
        bytesWritten &+= written13
        offset &+= written13
        let written14 = self.setInteger(value14, at: offset, endianness: endianness)
        bytesWritten &+= written14
        offset &+= written14
        let written15 = self.setInteger(value15, at: offset, endianness: endianness)
        bytesWritten &+= written15
        offset &+= written15
        return bytesWritten
    }
}
