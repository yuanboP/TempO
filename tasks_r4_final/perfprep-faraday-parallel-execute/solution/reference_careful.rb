# frozen_string_literal: true

path = File.join(Dir.pwd, 'lib/faraday/connection.rb')
source = File.read(path)
new_method = <<~'NEW'.rstrip
    def in_parallel(manager = nil, &block)
      @parallel_manager = manager || default_parallel_manager do
        warn 'Warning: `in_parallel` called but no parallel-capable adapter ' \
             'on Faraday stack'
        warn caller[2, 10].join("\n")
        nil
      end
      return block.call unless @parallel_manager

      if @parallel_manager.respond_to?(:execute)
        @parallel_manager.execute(&block)
      else
        block.call
        @parallel_manager.run
      end
    ensure
      @parallel_manager = nil
    end
NEW
pattern = /^    def in_parallel\(manager = nil\)\n.*?^    end(?=\n\n    # Sets the Hash proxy)/m
abort 'expected parent method not found' unless source.match?(pattern)
File.write(path, source.sub(pattern, new_method))
